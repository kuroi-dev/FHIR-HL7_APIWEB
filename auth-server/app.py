#!/usr/bin/env python3
"""
HEALTHCARE AUTHENTICATION SERVER
================================
Este sería el servidor de autenticación que manejaría usuarios finales
"""

from flask import Flask, request, jsonify
import jwt
import bcrypt
from datetime import datetime, timedelta
import uuid

app = Flask(__name__)

# Base de datos de usuarios (en producción sería PostgreSQL/MongoDB)
users_db = {
    "dr.jperez@hospital.com": {
        "id": "user-001",
        "username": "dr.jperez@hospital.com",
        "password_hash": bcrypt.hashpw("password123".encode('utf-8'), bcrypt.gensalt()),
        "role": "physician",
        "department": "cardiology",
        "hospital": "hospital-abc",
        "permissions": [
            "patient.read",
            "patient.write", 
            "observation.read",
            "observation.write",
            "medication.prescribe"
        ],
        "active": True,
        "last_login": None
    },
    "nurse.maria@hospital.com": {
        "id": "user-002", 
        "username": "nurse.maria@hospital.com",
        "password_hash": bcrypt.hashpw("nurse456".encode('utf-8'), bcrypt.gensalt()),
        "role": "nurse",
        "department": "emergency",
        "hospital": "hospital-abc",
        "permissions": [
            "patient.read",
            "observation.read", 
            "observation.write",
            "vitals.record"
        ],
        "active": True
    },
    "patient.carlos@email.com": {
        "id": "user-003",
        "username": "patient.carlos@email.com", 
        "password_hash": bcrypt.hashpw("patient789".encode('utf-8'), bcrypt.gensalt()),
        "role": "patient",
        "patient_id": "PAT-12345",
        "hospital": "hospital-abc",
        "permissions": [
            "own.data.read",
            "own.appointments.read"
        ],
        "active": True
    }
}

# Sesiones activas
active_sessions = {}

@app.route('/auth/login', methods=['POST'])
def login():
    """Login de usuario final con credenciales"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'username and password required'}), 400
    
    # Verificar usuario existe
    user = users_db.get(username)
    if not user:
        return jsonify({'error': 'invalid credentials'}), 401
    
    # Verificar contraseña
    if not bcrypt.checkpw(password.encode('utf-8'), user['password_hash']):
        return jsonify({'error': 'invalid credentials'}), 401
    
    # Usuario activo
    if not user['active']:
        return jsonify({'error': 'account disabled'}), 401
    
    # Generar JWT con contexto de usuario
    session_id = str(uuid.uuid4())
    now = datetime.utcnow()
    
    payload = {
        'sub': user['id'],
        'username': username,
        'role': user['role'],
        'permissions': user['permissions'],
        'department': user.get('department'),
        'hospital': user['hospital'],
        'session_id': session_id,
        'iat': now,
        'exp': now + timedelta(hours=8),  # 8 horas para usuarios
        'iss': 'healthcare-auth-server',
        'aud': ['fhir-api', 'hl7-api']
    }
    
    # Agregar contexto específico por rol
    if user['role'] == 'patient':
        payload['patient_id'] = user['patient_id']
        payload['data_access_filter'] = f"patient_id eq '{user['patient_id']}'"
    elif user['role'] in ['physician', 'nurse']:
        payload['department_access'] = user['department']
    
    token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')
    
    # Registrar sesión activa
    active_sessions[session_id] = {
        'user_id': user['id'],
        'username': username,
        'login_time': now,
        'last_activity': now,
        'ip_address': request.remote_addr
    }
    
    # Actualizar último login
    users_db[username]['last_login'] = now
    
    return jsonify({
        'access_token': token,
        'token_type': 'Bearer',
        'expires_in': 8 * 3600,  # 8 horas
        'user': {
            'id': user['id'],
            'username': username,
            'role': user['role'],
            'department': user.get('department'),
            'permissions': user['permissions']
        }
    })

@app.route('/auth/validate', methods=['POST'])
def validate_token():
    """Validar JWT token (usado por FHIR/HL7 APIs)"""
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'valid': False, 'error': 'missing token'}), 401
    
    token = auth_header.split(' ')[1]
    
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        
        # Verificar sesión activa
        session_id = payload.get('session_id')
        if session_id not in active_sessions:
            return jsonify({'valid': False, 'error': 'session expired'}), 401
        
        # Actualizar actividad
        active_sessions[session_id]['last_activity'] = datetime.utcnow()
        
        return jsonify({
            'valid': True,
            'user': {
                'id': payload['sub'],
                'username': payload['username'],
                'role': payload['role'],
                'permissions': payload['permissions'],
                'department': payload.get('department'),
                'patient_id': payload.get('patient_id')
            }
        })
        
    except jwt.ExpiredSignatureError:
        return jsonify({'valid': False, 'error': 'token expired'}), 401
    except jwt.InvalidTokenError:
        return jsonify({'valid': False, 'error': 'invalid token'}), 401

@app.route('/auth/logout', methods=['POST'])
def logout():
    """Cerrar sesión"""
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return jsonify({'message': 'logged out'}), 200
    
    try:
        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        session_id = payload.get('session_id')
        
        # Eliminar sesión activa
        if session_id in active_sessions:
            del active_sessions[session_id]
            
    except:
        pass  # Token inválido, pero aún así logout exitoso
    
    return jsonify({'message': 'logged out successfully'})

@app.route('/auth/users/<user_id>/permissions', methods=['GET'])
def get_user_permissions(user_id):
    """Obtener permisos de usuario (para verificación por APIs)"""
    # Encontrar usuario por ID
    user = None
    for username, user_data in users_db.items():
        if user_data['id'] == user_id:
            user = user_data
            break
    
    if not user:
        return jsonify({'error': 'user not found'}), 404
    
    return jsonify({
        'user_id': user_id,
        'role': user['role'],
        'permissions': user['permissions'],
        'department': user.get('department'),
        'hospital': user['hospital']
    })

if __name__ == '__main__':
    app.config['SECRET_KEY'] = 'healthcare-auth-secret-key-change-in-production'
    print("🔐 Starting Healthcare Authentication Server...")
    print("📊 Server URL: http://localhost:9000")
    print("🔑 Login: POST /auth/login")
    print("✅ Validate: POST /auth/validate") 
    print("🚪 Logout: POST /auth/logout")
    
    app.run(host='0.0.0.0', port=9000, debug=True)