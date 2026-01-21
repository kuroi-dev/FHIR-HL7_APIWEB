# FHIR R4 Testing Server 🏥

Servidor de pruebas FHIR R4 con autenticación OAuth 2.0 y soporte para SMART on FHIR.

## 📋 Descripción

Este servidor implementa un subconjunto de la especificación FHIR R4 para testing y desarrollo. Incluye:

- **Patient Resources**: Gestión de pacientes
- **Observation Resources**: Signos vitales y observaciones clínicas
- **OAuth 2.0**: Autenticación segura
- **SMART on FHIR**: Estándar de autorización para aplicaciones de salud

## 🚀 Instalación

```bash
# Clonar e instalar dependencias
cp .env.example .env
pip install -r requirements.txt

# Ejecutar servidor
python app.py
```

El servidor estará disponible en http://localhost:8080

## 🔐 Autenticación

### Obtener Token OAuth 2.0

```bash
curl -X POST http://localhost:8080/oauth/token \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "client_credentials",
    "client_id": "fhir-test-client",
    "client_secret": "test-secret"
  }'
```

Respuesta:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "patient/*.read patient/*.write"
}
```

## 📖 API Reference

### CapabilityStatement

```bash
GET /fhir/metadata
```

Retorna las capacidades del servidor FHIR.

### Patient Resources

#### Crear Paciente

```bash
POST /fhir/Patient
Authorization: Bearer <token>
Content-Type: application/json

{
  "resourceType": "Patient",
  "name": [{
    "use": "official",
    "given": ["Juan"],
    "family": "Pérez"
  }],
  "gender": "male",
  "birthDate": "1990-05-15",
  "active": true,
  "telecom": [{
    "system": "email",
    "value": "juan.perez@email.com",
    "use": "home"
  }]
}
```

#### Obtener Paciente

```bash
GET /fhir/Patient/{id}
Authorization: Bearer <token>
```

#### Buscar Pacientes

```bash
GET /fhir/Patient?name=Juan&gender=male
Authorization: Bearer <token>
```

### Observation Resources

#### Crear Observación

```bash
POST /fhir/Observation
Authorization: Bearer <token>
Content-Type: application/json

{
  "resourceType": "Observation",
  "status": "final",
  "category": [{
    "coding": [{
      "system": "http://terminology.hl7.org/CodeSystem/observation-category",
      "code": "vital-signs",
      "display": "Vital Signs"
    }]
  }],
  "code": {
    "coding": [{
      "system": "http://loinc.org",
      "code": "29463-7",
      "display": "Body Weight"
    }]
  },
  "subject": {
    "reference": "Patient/{patient-id}"
  },
  "effectiveDateTime": "2024-01-21T12:00:00Z",
  "valueQuantity": {
    "value": 70.5,
    "unit": "kg",
    "system": "http://unitsofmeasure.org",
    "code": "kg"
  }
}
```

## 🧪 Testing

Usa el cliente de pruebas incluido:

```bash
python test_client.py
```

Esto ejecutará un conjunto completo de tests que incluye:
- ✅ Health check
- 🔐 Autenticación OAuth
- 👤 Creación y búsqueda de pacientes
- 📊 Creación de observaciones
- 🔍 Búsquedas con parámetros

## 🏗️ Arquitectura

```
app.py
├── OAuth 2.0 Authentication
│   ├── Token endpoint (/oauth/token)
│   └── JWT validation middleware
├── FHIR Metadata
│   └── CapabilityStatement (/fhir/metadata)
├── Patient Resources
│   ├── Create (POST /fhir/Patient)
│   ├── Read (GET /fhir/Patient/{id})
│   └── Search (GET /fhir/Patient)
└── Observation Resources
    ├── Create (POST /fhir/Observation)
    └── Read (GET /fhir/Observation/{id})
```

## ⚙️ Configuración

### Variables de Entorno (.env)

```bash
# Seguridad
SECRET_KEY=tu-clave-secreta-muy-segura
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=1

# OAuth 2.0
CLIENT_ID=fhir-test-client
CLIENT_SECRET=tu-client-secret

# Servidor
HOST=0.0.0.0
PORT=8080
DEBUG=True

# FHIR
FHIR_VERSION=4.0.1
FHIR_BASE_URL=http://localhost:8080/fhir
```

## 🐳 Docker

```bash
# Construir imagen
docker build -t fhir-testing-server .

# Ejecutar contenedor
docker run -p 8080:8080 -e SECRET_KEY=mi-clave-secreta fhir-testing-server
```

## 🔒 Seguridad

### Características de Seguridad

- 🔐 **OAuth 2.0** con JWT tokens
- ⏰ **Expiración de tokens** configurable
- 🛡️ **Middleware de autenticación** en endpoints protegidos
- 🚫 **CORS** configurado para desarrollo
- 📝 **Validación** de recursos FHIR

### Para Producción

⚠️ **Cambios requeridos para producción:**

1. **Cambiar SECRET_KEY** por una clave criptográficamente segura
2. **Usar base de datos** real (PostgreSQL/MongoDB) en lugar de memoria
3. **Implementar HTTPS** con certificados SSL
4. **Configurar CORS** para dominios específicos
5. **Agregar rate limiting** y throttling
6. **Implementar logging** y auditoría completa
7. **Usar sistema de secretos** (AWS Secrets Manager, Azure Key Vault)

## 📊 Monitoreo

### Health Check

```bash
GET /health
```

Respuesta:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-21T12:00:00Z",
  "service": "FHIR Testing Server",
  "version": "1.0.0"
}
```

### Metrics

En desarrollo - próximas versiones incluirán:
- 📈 Métricas de Prometheus
- 📊 Dashboard de Grafana
- 🚨 Alertas de sistema

## 🐛 Resolución de Problemas

### Errores Comunes

1. **401 Unauthorized**
   - Verificar que el token OAuth esté presente
   - Verificar que el token no haya expirado
   - Verificar credentials del cliente

2. **400 Bad Request**
   - Verificar formato JSON del recurso FHIR
   - Verificar campos requeridos (resourceType, etc.)

3. **404 Not Found**
   - Verificar que el recurso exista
   - Verificar ID del recurso

### Debug Mode

```bash
# Ejecutar en modo debug
DEBUG=True python app.py
```

Esto habilitará:
- 🔍 Logs detallados
- 🔄 Recarga automática
- 📋 Stack traces completos

## 📚 Referencias

- [FHIR R4 Specification](https://hl7.org/fhir/R4/)
- [SMART on FHIR](https://docs.smarthealthit.org/)
- [OAuth 2.0 RFC](https://tools.ietf.org/html/rfc6749)
- [JWT Specification](https://tools.ietf.org/html/rfc7519)

---

🏥 **Hecho para el testing seguro de aplicaciones de salud**