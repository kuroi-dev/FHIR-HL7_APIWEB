"""
MIDDLEWARE DE SEGURIDAD MEJORADO
===============================
Para validar usuarios finales en APIs FHIR/HL7
"""

import requests
from functools import wraps
from flask import request, jsonify, abort

def require_user_auth(required_permissions=None):
    """
    Decorator mejorado que valida usuarios finales
    Verifica permisos específicos y aplica filtros de datos
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            auth_header = request.headers.get('Authorization')
            if not auth_header:
                abort(401, description="Authorization header required")
            
            try:
                # Validar token con el auth server
                auth_response = requests.post(
                    'http://localhost:9000/auth/validate',
                    headers={'Authorization': auth_header}
                )
                
                if auth_response.status_code != 200:
                    abort(401, description="Invalid or expired token")
                
                user_info = auth_response.json()['user']
                
                # Verificar permisos específicos
                if required_permissions:
                    user_permissions = user_info.get('permissions', [])
                    
                    for required_perm in required_permissions:
                        if required_perm not in user_permissions:
                            abort(403, description=f"Missing permission: {required_perm}")
                
                # Agregar contexto de usuario a la request
                request.current_user = user_info
                
                return f(*args, **kwargs)
                
            except requests.RequestException:
                abort(500, description="Authentication service unavailable")
            except Exception as e:
                abort(401, description=f"Authentication error: {str(e)}")
        
        return decorated_function
    return decorator

# EJEMPLOS DE USO EN LOS ENDPOINTS:

# 1. FHIR Patient - Solo médicos y enfermeras pueden leer pacientes
@app.route('/fhir/Patient/<patient_id>', methods=['GET'])
@require_user_auth(required_permissions=['patient.read'])
def get_patient(patient_id):
    """Get Patient by ID con control de acceso por rol"""
    user = request.current_user
    
    # Filtro por rol
    if user['role'] == 'patient':
        # Los pacientes solo pueden ver sus propios datos
        if user.get('patient_id') != patient_id:
            abort(403, description="Access denied: can only view own data")
    
    elif user['role'] == 'nurse':
        # Las enfermeras solo pueden ver pacientes de su departamento
        patient = patients.get(patient_id)
        if patient and patient.get('department') != user.get('department'):
            abort(403, description="Access denied: different department")
    
    # Los médicos pueden ver cualquier paciente de su hospital
    
    if patient_id not in patients:
        abort(404, description="Patient not found")
    
    return jsonify(patients[patient_id])

# 2. HL7 Message Processing - Solo sistemas autorizados
@app.route('/hl7/process', methods=['POST'])
@require_user_auth(required_permissions=['hl7.process'])
def process_hl7_message():
    """Process HL7 message con auditoría de usuario"""
    user = request.current_user
    
    # ... lógica de procesamiento ...
    
    # Agregar auditoría de quien procesó el mensaje
    processed_data = {
        'id': process_id,
        'processed_at': datetime.utcnow().isoformat(),
        'message': hl7_msg.to_dict(),
        'processed_by': {
            'user_id': user['id'],
            'username': user['username'],
            'role': user['role'],
            'department': user.get('department')
        },
        'audit_trail': {
            'action': 'HL7_MESSAGE_PROCESSED',
            'timestamp': datetime.utcnow().isoformat(),
            'user_context': user
        }
    }
    
    return jsonify({
        'process_id': process_id,
        'status': 'success',
        'processed_by': user['username']
    })

# 3. Observaciones médicas - Permisos granulares
@app.route('/fhir/Observation', methods=['POST'])
@require_user_auth(required_permissions=['observation.write'])
def create_observation():
    """Create observation con validación de permisos"""
    user = request.current_user
    data = request.get_json()
    
    # Validar que el usuario puede crear observaciones para este paciente
    patient_ref = data.get('subject', {}).get('reference', '')
    patient_id = patient_ref.replace('Patient/', '')
    
    if user['role'] == 'nurse':
        # Enfermeras solo pueden crear observaciones básicas
        allowed_categories = ['vital-signs', 'assessment']
        obs_category = data.get('category', [{}])[0].get('coding', [{}])[0].get('code')
        
        if obs_category not in allowed_categories:
            abort(403, description="Nurses can only create vital signs and assessments")
    
    # Agregar metadatos de quien creó la observación
    data['meta'] = {
        'lastUpdated': datetime.utcnow().isoformat() + "Z",
        'versionId': "1",
        'source': f"#{user['username']}"
    }
    
    return create_observation_logic(data)

"""