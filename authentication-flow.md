"""
FLUJO DE AUTENTICACIÓN PARA USUARIOS FINALES
===========================================

1. USUARIO HACE LOGIN
   ┌─────────────────┐
   │ Dr. Juan Pérez  │
   │ Username: jperez│───┐
   │ Password: *****  │   │
   │ MFA: 123456     │   │
   └─────────────────┘   │
                         ▼
   ┌─────────────────────────────────────┐
   │    AUTHENTICATION SERVER           │
   │                                     │
   │ 1. Verify credentials               │
   │ 2. Check user roles & permissions  │
   │ 3. Generate JWT with user context  │
   │ 4. Apply RBAC (Role-Based Access)  │
   └─────────────────────────────────────┘
                         │
                         ▼
   ┌─────────────────────────────────────┐
   │           JWT TOKEN                 │
   │                                     │
   │ {                                   │
   │   "sub": "dr.jperez@hospital.com",  │
   │   "role": "physician",              │
   │   "permissions": [                  │
   │     "patient.read",                 │
   │     "observation.write",            │
   │     "medication.prescribe"          │
   │   ],                                │
   │   "department": "cardiology",       │
   │   "hospital": "hospital-abc",       │
   │   "exp": 1640995200                │
   │ }                                   │
   └─────────────────────────────────────┘

2. FRONTEND USA JWT
   ┌─────────────────┐
   │  Medical App    │
   │                 │
   │ Authorization:  │───┐
   │ Bearer eyJ0...   │   │
   └─────────────────┘   │
                         ▼
   ┌─────────────────────────────────────┐
   │         FHIR/HL7 APIs              │
   │                                     │
   │ 1. Validate JWT signature           │
   │ 2. Check token expiration           │
   │ 3. Verify user permissions          │
   │ 4. Apply data filtering by role     │
   │ 5. Return authorized data only      │
   └─────────────────────────────────────┘

3. CONTROL DE ACCESO GRANULAR
   
   MÉDICO CARDIÓLOGO:
   ✅ Puede ver pacientes de cardiología
   ✅ Puede crear observaciones médicas
   ✅ Puede prescribir medicamentos
   ❌ NO puede ver pacientes de pediatría
   ❌ NO puede acceder a datos administrativos
   
   ENFERMERA:
   ✅ Puede ver signos vitales
   ✅ Puede registrar observaciones básicas
   ❌ NO puede prescribir medicamentos
   ❌ NO puede ver datos financieros
   
   PACIENTE:
   ✅ Puede ver SUS PROPIOS datos médicos
   ✅ Puede ver sus citas y resultados
   ❌ NO puede ver datos de otros pacientes
   ❌ NO puede modificar prescripciones
"""