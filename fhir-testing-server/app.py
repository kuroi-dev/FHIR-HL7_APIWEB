#!/usr/bin/env python3
"""
FHIR R4 API Testing Server with OAuth 2.0 and SMART on FHIR
Secure healthcare data API for testing purposes
"""

from flask import Flask, request, jsonify, abort
from flask_cors import CORS
from functools import wraps
import jwt
import json
import uuid
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'healthcare-secret-key-change-in-production')
app.config['JWT_ALGORITHM'] = 'HS256'
app.config['JWT_EXPIRATION_HOURS'] = 1

# In-memory storage for testing (Se usa una base de datos en producción)
patients = {}
observations = {}
medications = {}
access_tokens = {}

class FHIRResource:
    """Base class for FHIR resources"""
    def __init__(self, resource_type):
        self.resourceType = resource_type
        self.id = str(uuid.uuid4())
        self.meta = {
            "lastUpdated": datetime.utcnow().isoformat() + "Z",
            "versionId": "1"
        }

class Patient(FHIRResource):
    """FHIR Patient resource"""
    def __init__(self, given_name, family_name, gender="unknown", birth_date=None):
        super().__init__("Patient")
        self.name = [{
            "use": "official",
            "given": [given_name],
            "family": family_name
        }]
        self.gender = gender
        if birth_date:
            self.birthDate = birth_date
        self.active = True

def require_auth(f):
    """Decorator to require OAuth 2.0 authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            abort(401, description="Authorization header required")
        
        try:
            # Extract Bearer token
            token = auth_header.split(' ')[1] if ' ' in auth_header else auth_header
            
            # Verify JWT token
            payload = jwt.decode(
                token, 
                app.config['SECRET_KEY'], 
                algorithms=[app.config['JWT_ALGORITHM']]
            )
            
            # Check if token is in our active tokens
            if token not in access_tokens:
                abort(401, description="Invalid token")
            
            request.current_user = payload
            
        except jwt.ExpiredSignatureError:
            abort(401, description="Token has expired")
        except jwt.InvalidTokenError:
            abort(401, description="Invalid token")
        
        return f(*args, **kwargs)
    return decorated_function

# OAuth 2.0 Endpoints
@app.route('/oauth/token', methods=['POST'])
def get_token():
    """OAuth 2.0 token endpoint"""
    data = request.get_json() or request.form.to_dict()
    
    client_id = data.get('client_id')
    client_secret = data.get('client_secret')
    grant_type = data.get('grant_type')
    
    # Validate client credentials (simplified for testing)
    if client_id != 'fhir-test-client' or client_secret != 'test-secret':
        return jsonify({'error': 'invalid_client'}), 401
    
    if grant_type != 'client_credentials':
        return jsonify({'error': 'unsupported_grant_type'}), 400
    
    # Generate JWT token
    payload = {
        'client_id': client_id,
        'scope': 'patient/*.read patient/*.write',
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS']),
        'iat': datetime.utcnow(),
        'iss': 'fhir-testing-server'
    }
    
    token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm=app.config['JWT_ALGORITHM'])
    
    # Store token
    access_tokens[token] = payload
    
    return jsonify({
        'access_token': token,
        'token_type': 'Bearer',
        'expires_in': app.config['JWT_EXPIRATION_HOURS'] * 3600,
        'scope': payload['scope']
    })

# FHIR Metadata Endpoint
@app.route('/fhir/metadata', methods=['GET'])
def capability_statement():
    """FHIR CapabilityStatement endpoint"""
    return jsonify({
        "resourceType": "CapabilityStatement",
        "id": "fhir-testing-server",
        "status": "active",
        "date": datetime.utcnow().isoformat() + "Z",
        "publisher": "Healthcare Testing Team",
        "kind": "instance",
        "implementation": {
            "description": "FHIR R4 Testing Server with OAuth 2.0",
            "url": request.url_root + "fhir"
        },
        "fhirVersion": "4.0.1",
        "format": ["json"],
        "rest": [{
            "mode": "server",
            "security": {
                "extension": [{
                    "url": "http://fhir-registry.smarthealthit.org/StructureDefinition/oauth-uris",
                    "extension": [{
                        "url": "token",
                        "valueUri": request.url_root + "oauth/token"
                    }]
                }],
                "service": [{
                    "coding": [{
                        "system": "http://hl7.org/fhir/restful-security-service",
                        "code": "OAuth",
                        "display": "OAuth2 using SMART-on-FHIR profile"
                    }]
                }]
            },
            "resource": [
                {
                    "type": "Patient",
                    "interaction": [
                        {"code": "read"},
                        {"code": "create"},
                        {"code": "search-type"}
                    ]
                },
                {
                    "type": "Observation",
                    "interaction": [
                        {"code": "read"},
                        {"code": "create"},
                        {"code": "search-type"}
                    ]
                }
            ]
        }]
    })

# Patient Endpoints
@app.route('/fhir/Patient', methods=['POST'])
@require_auth
def create_patient():
    """Create a new Patient resource"""
    data = request.get_json()
    
    if not data or data.get('resourceType') != 'Patient':
        abort(400, description="Invalid Patient resource")
    
    patient_id = str(uuid.uuid4())
    patient_data = {
        "resourceType": "Patient",
        "id": patient_id,
        "meta": {
            "lastUpdated": datetime.utcnow().isoformat() + "Z",
            "versionId": "1"
        },
        **{k: v for k, v in data.items() if k != 'resourceType'}
    }
    
    patients[patient_id] = patient_data
    
    return jsonify(patient_data), 201

@app.route('/fhir/Patient/<patient_id>', methods=['GET'])
@require_auth
def get_patient(patient_id):
    """Get Patient by ID"""
    if patient_id not in patients:
        abort(404, description="Patient not found")
    
    return jsonify(patients[patient_id])

@app.route('/fhir/Patient', methods=['GET'])
@require_auth
def search_patients():
    """Search Patients"""
    # Simple search implementation
    name = request.args.get('name')
    gender = request.args.get('gender')
    
    results = list(patients.values())
    
    if name:
        results = [p for p in results if any(
            name.lower() in (n.get('given', []) + [n.get('family', '')])
            for n in p.get('name', [])
        )]
    
    if gender:
        results = [p for p in results if p.get('gender') == gender]
    
    return jsonify({
        "resourceType": "Bundle",
        "type": "searchset",
        "total": len(results),
        "entry": [{"resource": patient} for patient in results]
    })

# Observation Endpoints
@app.route('/fhir/Observation', methods=['POST'])
@require_auth
def create_observation():
    """Create a new Observation resource"""
    data = request.get_json()
    
    if not data or data.get('resourceType') != 'Observation':
        abort(400, description="Invalid Observation resource")
    
    observation_id = str(uuid.uuid4())
    observation_data = {
        "resourceType": "Observation",
        "id": observation_id,
        "meta": {
            "lastUpdated": datetime.utcnow().isoformat() + "Z",
            "versionId": "1"
        },
        "status": "final",
        **{k: v for k, v in data.items() if k != 'resourceType'}
    }
    
    observations[observation_id] = observation_data
    
    return jsonify(observation_data), 201

@app.route('/fhir/Observation/<observation_id>', methods=['GET'])
@require_auth
def get_observation(observation_id):
    """Get Observation by ID"""
    if observation_id not in observations:
        abort(404, description="Observation not found")
    
    return jsonify(observations[observation_id])

# Home Page
@app.route('/', methods=['GET'])
def home_page():
    """Welcome page with API documentation"""
    html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>🏥 FHIR Testing Server</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }}
        .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; }}
        h2 {{ color: #34495e; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
        .endpoint {{ background: #ecf0f1; padding: 10px; margin: 10px 0; border-radius: 5px; }}
        .method {{ color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold; }}
        .get {{ background: #2ecc71; }}
        .post {{ background: #e74c3c; }}
        code {{ background: #ecf0f1; padding: 2px 5px; border-radius: 3px; }}
        .status {{ color: #27ae60; font-weight: bold; }}
        .info {{ background: #e8f6ff; border-left: 4px solid #3498db; padding: 10px; margin: 10px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🏥 FHIR R4 Testing Server</h1>
        <p class="status">✅ Server Status: ONLINE</p>
        <p><strong>Base URL:</strong> <code>{request.url_root}</code></p>
        <p><strong>FHIR Version:</strong> R4 (4.0.1)</p>
        <p><strong>Security:</strong> OAuth 2.0 + JWT</p>
        
        <div class="info">
            <strong>📋 Nota:</strong> Esta es una API REST. Usa herramientas como Postman, curl, o los clientes de prueba Python para interactuar con los endpoints.
        </div>

        <h2>🔐 Authentication</h2>
        <div class="endpoint">
            <span class="method post">POST</span> <code>/oauth/token</code>
            <p>Obtener token OAuth 2.0 con client_credentials grant</p>
            <pre>{{ "grant_type": "client_credentials", "client_id": "fhir-test-client", "client_secret": "test-secret" }}</pre>
        </div>

        <h2>📊 FHIR Metadata</h2>
        <div class="endpoint">
            <span class="method get">GET</span> <a href="/fhir/metadata" target="_blank"><code>/fhir/metadata</code></a>
            <p>CapabilityStatement del servidor FHIR</p>
        </div>

        <h2>👥 Patient Resources</h2>
        <div class="endpoint">
            <span class="method post">POST</span> <code>/fhir/Patient</code>
            <p>Crear nuevo paciente (requiere auth)</p>
        </div>
        <div class="endpoint">
            <span class="method get">GET</span> <code>/fhir/Patient/{{id}}</code>
            <p>Obtener paciente por ID (requiere auth)</p>
        </div>
        <div class="endpoint">
            <span class="method get">GET</span> <code>/fhir/Patient?name=Juan&gender=male</code>
            <p>Buscar pacientes (requiere auth)</p>
        </div>

        <h2>📈 Observation Resources</h2>
        <div class="endpoint">
            <span class="method post">POST</span> <code>/fhir/Observation</code>
            <p>Crear observación médica (requiere auth)</p>
        </div>
        <div class="endpoint">
            <span class="method get">GET</span> <code>/fhir/Observation/{{id}}</code>
            <p>Obtener observación por ID (requiere auth)</p>
        </div>

        <h2>💚 Health Check</h2>
        <div class="endpoint">
            <span class="method get">GET</span> <a href="/health" target="_blank"><code>/health</code></a>
            <p>Estado del servidor</p>
        </div>

        <h2>🧪 Testing</h2>
        <p>Para probar la API, ejecuta:</p>
        <pre>cd fhir-testing-server
python test_client.py</pre>
        
        <hr>
        <p><small>🔗 <strong>HL7 Processor:</strong> <a href="http://localhost:8081" target="_blank">http://localhost:8081</a></small></p>
        <p><small>⚡ Timestamp: {datetime.utcnow().isoformat()}Z</small></p>
    </div>
</body>
</html>
    """
    return html_content

# Health Check
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service": "FHIR Testing Server",
        "version": "1.0.0"
    })

@app.errorhandler(401)
def unauthorized(error):
    return jsonify({
        "resourceType": "OperationOutcome",
        "issue": [{
            "severity": "error",
            "code": "security",
            "diagnostics": str(error.description)
        }]
    }), 401

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "resourceType": "OperationOutcome",
        "issue": [{
            "severity": "error",
            "code": "not-found",
            "diagnostics": str(error.description)
        }]
    }), 404

if __name__ == '__main__':
    print("🏥 Starting FHIR Testing Server...")
    print(f"📊 Server URL: http://localhost:8080")
    print(f"🔐 OAuth Token: POST /oauth/token")
    print(f"📋 FHIR Metadata: GET /fhir/metadata")
    print(f"👤 Patients: POST/GET /fhir/Patient")
    print(f"📈 Observations: POST/GET /fhir/Observation")
    
    app.run(host='0.0.0.0', port=8080, debug=True)