#!/usr/bin/env python3
"""
HL7 v2.x Message Processor with OAuth 2.0 Security
Secure HL7 message handling and validation
"""

from flask import Flask, request, jsonify, abort
from flask_cors import CORS
from functools import wraps
import jwt
import re
import uuid
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'hl7-secret-key-change-in-production')
app.config['JWT_ALGORITHM'] = 'HS256'
app.config['JWT_EXPIRATION_HOURS'] = 1

# In-memory storage for testing
hl7_messages = {}
access_tokens = {}
processed_messages = {}

class HL7Message:
    """HL7 v2.x Message Parser and Validator"""
    
    def __init__(self, message_text):
        self.raw_message = message_text
        self.segments = []
        self.message_type = None
        self.control_id = None
        self.timestamp = datetime.utcnow()
        self.errors = []
        self._parse_message()
    
    def _parse_message(self):
        """Parse HL7 message into segments"""
        try:
            lines = self.raw_message.strip().split('\r')
            if not lines:
                lines = self.raw_message.strip().split('\n')
            
            for line in lines:
                if line.strip():
                    self.segments.append(self._parse_segment(line))
            
            # Extract message type from MSH segment
            msh_segment = next((s for s in self.segments if s['type'] == 'MSH'), None)
            if msh_segment:
                self.message_type = msh_segment['fields'].get('9', {}).get('1', 'Unknown')
                self.control_id = msh_segment['fields'].get('10', 'No-Control-ID')
            
        except Exception as e:
            self.errors.append(f"Parse error: {str(e)}")
    
    def _parse_segment(self, segment_line):
        """Parse individual HL7 segment"""
        if not segment_line or len(segment_line) < 3:
            raise ValueError("Invalid segment")
        
        segment_type = segment_line[:3]
        fields = {}
        
        if segment_type == 'MSH':
            # MSH segment has special field separator handling
            field_sep = segment_line[3] if len(segment_line) > 3 else '|'
            parts = segment_line.split(field_sep)
            
            for i, part in enumerate(parts[1:], start=1):  # Skip MSH itself
                components = part.split('^') if '^' in part else [part]
                if len(components) == 1:
                    fields[str(i)] = components[0]
                else:
                    fields[str(i)] = {str(j+1): comp for j, comp in enumerate(components)}
        else:
            # Regular segments
            parts = segment_line.split('|')
            for i, part in enumerate(parts[1:], start=1):  # Skip segment type
                components = part.split('^') if '^' in part else [part]
                if len(components) == 1:
                    fields[str(i)] = components[0]
                else:
                    fields[str(i)] = {str(j+1): comp for j, comp in enumerate(components)}
        
        return {
            'type': segment_type,
            'raw': segment_line,
            'fields': fields
        }
    
    def validate(self):
        """Validate HL7 message structure"""
        validation_errors = []
        
        # Check for required MSH segment
        msh_segments = [s for s in self.segments if s['type'] == 'MSH']
        if not msh_segments:
            validation_errors.append("Missing required MSH (Message Header) segment")
        elif len(msh_segments) > 1:
            validation_errors.append("Multiple MSH segments found")
        
        # Validate message type
        if not self.message_type:
            validation_errors.append("Unable to determine message type")
        
        # Check control ID
        if not self.control_id:
            validation_errors.append("Missing message control ID")
        
        return validation_errors
    
    def to_dict(self):
        """Convert HL7 message to dictionary representation"""
        return {
            'message_type': self.message_type,
            'control_id': self.control_id,
            'timestamp': self.timestamp.isoformat(),
            'segments': self.segments,
            'errors': self.errors,
            'raw_message': self.raw_message
        }

def require_auth(f):
    """Decorator to require OAuth 2.0 authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            abort(401, description="Authorization header required")
        
        try:
            token = auth_header.split(' ')[1] if ' ' in auth_header else auth_header
            
            payload = jwt.decode(
                token, 
                app.config['SECRET_KEY'], 
                algorithms=[app.config['JWT_ALGORITHM']]
            )
            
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
    
    if client_id != 'hl7-test-client' or client_secret != 'test-secret':
        return jsonify({'error': 'invalid_client'}), 401
    
    if grant_type != 'client_credentials':
        return jsonify({'error': 'unsupported_grant_type'}), 400
    
    payload = {
        'client_id': client_id,
        'scope': 'hl7.read hl7.write hl7.process',
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS']),
        'iat': datetime.utcnow(),
        'iss': 'hl7-message-processor'
    }
    
    token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm=app.config['JWT_ALGORITHM'])
    access_tokens[token] = payload
    
    return jsonify({
        'access_token': token,
        'token_type': 'Bearer',
        'expires_in': app.config['JWT_EXPIRATION_HOURS'] * 3600,
        'scope': payload['scope']
    })

# HL7 Message Processing Endpoints
@app.route('/hl7/process', methods=['POST'])
@require_auth
def process_hl7_message():
    """Process and validate HL7 message"""
    content_type = request.headers.get('Content-Type', '')
    
    if 'application/json' in content_type:
        data = request.get_json()
        if not data or 'message' not in data:
            abort(400, description="JSON payload must contain 'message' field")
        message_text = data['message']
    else:
        # Raw HL7 message in body
        message_text = request.get_data(as_text=True)
        if not message_text:
            abort(400, description="Empty message body")
    
    # Parse HL7 message
    hl7_msg = HL7Message(message_text)
    
    # Validate message
    validation_errors = hl7_msg.validate()
    
    # Generate processing ID
    process_id = str(uuid.uuid4())
    
    # Store processed message
    processed_data = {
        'id': process_id,
        'processed_at': datetime.utcnow().isoformat(),
        'message': hl7_msg.to_dict(),
        'validation_errors': validation_errors,
        'status': 'error' if validation_errors else 'success',
        'processed_by': request.current_user.get('client_id')
    }
    
    processed_messages[process_id] = processed_data
    
    return jsonify({
        'process_id': process_id,
        'status': processed_data['status'],
        'message_type': hl7_msg.message_type,
        'control_id': hl7_msg.control_id,
        'validation_errors': validation_errors,
        'segments_count': len(hl7_msg.segments),
        'processed_at': processed_data['processed_at']
    }), 200 if not validation_errors else 400

@app.route('/hl7/messages/<process_id>', methods=['GET'])
@require_auth
def get_processed_message(process_id):
    """Get processed message details"""
    if process_id not in processed_messages:
        abort(404, description="Processed message not found")
    
    return jsonify(processed_messages[process_id])

@app.route('/hl7/messages', methods=['GET'])
@require_auth
def list_processed_messages():
    """List all processed messages"""
    limit = int(request.args.get('limit', 50))
    offset = int(request.args.get('offset', 0))
    status_filter = request.args.get('status')
    
    messages = list(processed_messages.values())
    
    if status_filter:
        messages = [m for m in messages if m['status'] == status_filter]
    
    # Sort by processed_at descending
    messages.sort(key=lambda x: x['processed_at'], reverse=True)
    
    # Apply pagination
    total = len(messages)
    messages = messages[offset:offset + limit]
    
    return jsonify({
        'total': total,
        'limit': limit,
        'offset': offset,
        'messages': messages
    })

@app.route('/hl7/validate', methods=['POST'])
@require_auth
def validate_hl7_message():
    """Validate HL7 message without processing"""
    content_type = request.headers.get('Content-Type', '')
    
    if 'application/json' in content_type:
        data = request.get_json()
        if not data or 'message' not in data:
            abort(400, description="JSON payload must contain 'message' field")
        message_text = data['message']
    else:
        message_text = request.get_data(as_text=True)
        if not message_text:
            abort(400, description="Empty message body")
    
    hl7_msg = HL7Message(message_text)
    validation_errors = hl7_msg.validate()
    
    return jsonify({
        'valid': len(validation_errors) == 0,
        'message_type': hl7_msg.message_type,
        'control_id': hl7_msg.control_id,
        'segments_count': len(hl7_msg.segments),
        'validation_errors': validation_errors,
        'segments': [{'type': s['type'], 'field_count': len(s['fields'])} for s in hl7_msg.segments]
    })

# Home Page
@app.route('/', methods=['GET'])
def home_page():
    """Welcome page with API documentation"""
    html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>📧 HL7 Message Processor</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }}
        .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; }}
        h2 {{ color: #34495e; border-bottom: 2px solid #e74c3c; padding-bottom: 10px; }}
        .endpoint {{ background: #ecf0f1; padding: 10px; margin: 10px 0; border-radius: 5px; }}
        .method {{ color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold; }}
        .get {{ background: #2ecc71; }}
        .post {{ background: #e74c3c; }}
        code {{ background: #ecf0f1; padding: 2px 5px; border-radius: 3px; }}
        .status {{ color: #27ae60; font-weight: bold; }}
        .info {{ background: #ffe8e8; border-left: 4px solid #e74c3c; padding: 10px; margin: 10px 0; }}
        .stats {{ background: #e8f5e8; border: 1px solid #27ae60; padding: 10px; border-radius: 5px; }}
        pre {{ background: #2c3e50; color: #ecf0f1; padding: 10px; border-radius: 5px; overflow-x: auto; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📧 HL7 v2.x Message Processor</h1>
        <p class="status">✅ Server Status: ONLINE</p>
        <p><strong>Base URL:</strong> <code>{request.url_root}</code></p>
        <p><strong>HL7 Version:</strong> v2.5 Compatible</p>
        <p><strong>Security:</strong> OAuth 2.0 + JWT</p>
        
        <div class="stats">
            <strong>📊 Stats:</strong> {len(processed_messages)} mensajes procesados
        </div>

        <div class="info">
            <strong>📋 Nota:</strong> Esta es una API REST para procesar mensajes HL7. Envía mensajes ADT, ORU, ORM y más.
        </div>

        <h2>🔐 Authentication</h2>
        <div class="endpoint">
            <span class="method post">POST</span> <code>/oauth/token</code>
            <p>Obtener token OAuth 2.0</p>
            <pre>{{ "grant_type": "client_credentials", "client_id": "hl7-test-client", "client_secret": "test-secret" }}</pre>
        </div>

        <h2>📨 Message Processing</h2>
        <div class="endpoint">
            <span class="method post">POST</span> <code>/hl7/process</code>
            <p>Procesar y almacenar mensaje HL7 (requiere auth)</p>
            <pre>{{ "message": "MSH|^~\\&|SENDING_APP|FACILITY|RECEIVING_APP|FACILITY|20240121120000||ADT^A01|12345|P|2.5\rPID|1|123456|..." }}</pre>
        </div>

        <div class="endpoint">
            <span class="method post">POST</span> <code>/hl7/validate</code>
            <p>Validar mensaje HL7 sin procesar (requiere auth)</p>
        </div>

        <h2>📋 Message Management</h2>
        <div class="endpoint">
            <span class="method get">GET</span> <code>/hl7/messages</code>
            <p>Listar mensajes procesados (requiere auth)</p>
        </div>

        <div class="endpoint">
            <span class="method get">GET</span> <code>/hl7/messages/{{process_id}}</code>
            <p>Obtener mensaje específico por ID (requiere auth)</p>
        </div>

        <h2>📁 Tipos de Mensajes Soportados</h2>
        <ul>
            <li><strong>ADT^A01:</strong> Patient Admission</li>
            <li><strong>ADT^A02:</strong> Patient Transfer</li>
            <li><strong>ADT^A03:</strong> Patient Discharge</li>
            <li><strong>ORU^R01:</strong> Laboratory Results</li>
            <li><strong>ORM^O01:</strong> Order Message</li>
            <li><strong>Y más...</strong> Formatos HL7 v2.x estándar</li>
        </ul>

        <h2>💚 Health Check</h2>
        <div class="endpoint">
            <span class="method get">GET</span> <a href="/health" target="_blank"><code>/health</code></a>
            <p>Estado del servidor y estadísticas</p>
        </div>

        <h2>🧪 Testing</h2>
        <p>Para probar el procesador, ejecuta:</p>
        <pre>cd hl7-message-processor
python test_client.py</pre>
        
        <hr>
        <p><small>🔗 <strong>FHIR Server:</strong> <a href="http://localhost:8080" target="_blank">http://localhost:8080</a></small></p>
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
        "service": "HL7 Message Processor",
        "version": "1.0.0",
        "processed_messages": len(processed_messages)
    })

@app.errorhandler(401)
def unauthorized(error):
    return jsonify({
        "error": "unauthorized",
        "message": str(error.description)
    }), 401

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": "not_found",
        "message": str(error.description)
    }), 404

@app.errorhandler(400)
def bad_request(error):
    return jsonify({
        "error": "bad_request",
        "message": str(error.description)
    }), 400

if __name__ == '__main__':
    print("🏥 Starting HL7 Message Processor...")
    print(f"📊 Server URL: http://localhost:8081")
    print(f"🔐 OAuth Token: POST /oauth/token")
    print(f"📨 Process HL7: POST /hl7/process")
    print(f"✅ Validate HL7: POST /hl7/validate")
    print(f"📋 List Messages: GET /hl7/messages")
    
    app.run(host='0.0.0.0', port=8081, debug=True)