# HL7 v2.x Message Processor 📧

Procesador seguro de mensajes HL7 v2.x con autenticación OAuth 2.0 y validación completa.

## 📋 Descripción

Este procesador maneja mensajes HL7 v2.x para sistemas de salud. Incluye:

- **Procesamiento** de mensajes ADT, ORU, ORM, y más
- **Validación** de estructura y contenido
- **OAuth 2.0** para autenticación segura
- **Almacenamiento** de mensajes procesados
- **APIs REST** para integración

## 🚀 Instalación

```bash
# Clonar e instalar dependencias
cp .env.example .env
pip install -r requirements.txt

# Ejecutar procesador
python app.py
```

El servidor estará disponible en http://localhost:8081

## 🔐 Autenticación

### Obtener Token OAuth 2.0

```bash
curl -X POST http://localhost:8081/oauth/token \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "client_credentials",
    "client_id": "hl7-test-client",
    "client_secret": "test-secret"
  }'
```

Respuesta:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "hl7.read hl7.write hl7.process"
}
```

## 📖 API Reference

### Procesar Mensaje HL7

#### JSON Payload

```bash
POST /hl7/process
Authorization: Bearer <token>
Content-Type: application/json

{
  "message": "MSH|^~\\&|SENDING_APP|FACILITY|RECEIVING_APP|FACILITY|20240121120000||ADT^A01|12345|P|2.5\rPID|1|123456|123456^^^HOSPITAL^MR||PÉREZ^JUAN^MIGUEL||19900515|M|||123 MAIN ST^^CITY^STATE^12345"
}
```

#### Raw HL7 Message

```bash
POST /hl7/process
Authorization: Bearer <token>
Content-Type: text/plain

MSH|^~\&|SENDING_APP|FACILITY|RECEIVING_APP|FACILITY|20240121120000||ADT^A01|12345|P|2.5
PID|1|123456|123456^^^HOSPITAL^MR||PÉREZ^JUAN^MIGUEL||19900515|M|||123 MAIN ST^^CITY^STATE^12345
PV1|1|I|WARD^ROOM^BED|E|||^DOCTOR^ATTENDING|||MED|||A|||^DOCTOR^ATTENDING|INP|2
```

Respuesta:
```json
{
  "process_id": "uuid-del-proceso",
  "status": "success",
  "message_type": "ADT^A01",
  "control_id": "12345",
  "validation_errors": [],
  "segments_count": 3,
  "processed_at": "2024-01-21T12:00:00Z"
}
```

### Validar Mensaje

```bash
POST /hl7/validate
Authorization: Bearer <token>
Content-Type: application/json

{
  "message": "MSH|^~\\&|SENDING_APP..."
}
```

Respuesta:
```json
{
  "valid": true,
  "message_type": "ADT^A01",
  "control_id": "12345",
  "segments_count": 3,
  "validation_errors": [],
  "segments": [
    {"type": "MSH", "field_count": 12},
    {"type": "PID", "field_count": 18},
    {"type": "PV1", "field_count": 15}
  ]
}
```

### Obtener Mensaje Procesado

```bash
GET /hl7/messages/{process_id}
Authorization: Bearer <token>
```

### Listar Mensajes Procesados

```bash
GET /hl7/messages?limit=10&offset=0&status=success
Authorization: Bearer <token>
```

## 📨 Tipos de Mensajes Soportados

### ADT (Admission, Discharge, Transfer)

```
ADT^A01 - Patient Admission
ADT^A02 - Patient Transfer
ADT^A03 - Patient Discharge
ADT^A04 - Patient Registration
ADT^A08 - Patient Information Update
```

### ORU (Observation Result)

```
ORU^R01 - Laboratory Results
ORU^R03 - Display Response
```

### ORM (Order Message)

```
ORM^O01 - Order Message
```

## 🧪 Testing

Usa el cliente de pruebas incluido:

```bash
python test_client.py
```

Esto ejecutará tests con:
- ✅ Health check
- 🔐 Autenticación OAuth
- 📨 Procesamiento de ADT^A01
- 🔬 Procesamiento de ORU^R01
- ❌ Validación de mensajes inválidos
- 📊 Consulta de mensajes procesados

### Mensajes de Ejemplo

El archivo `test_client.py` incluye mensajes HL7 de ejemplo:

#### ADT^A01 (Admisión de Paciente)
```
MSH|^~\&|SENDING_APPLICATION|SENDING_FACILITY|RECEIVING_APPLICATION|RECEIVING_FACILITY|20240121120000||ADT^A01|12345|P|2.5
EVN|A01|20240121120000|||^SMITH^JOHN
PID|1|123456|123456^^^HOSPITAL^MR||PÉREZ^JUAN^MIGUEL||19900515|M||...
PV1|1|I|WARD^ROOM^BED|E|||^DOCTOR^ATTENDING|||MED|||A||...
```

#### ORU^R01 (Resultados de Laboratorio)
```
MSH|^~\&|LAB|HOSPITAL|EMR|HOSPITAL|20240121130000||ORU^R01^ORU_R01|MSG001|P|2.5
PID|1|987654|987654^^^HOSPITAL^MR||GARCÍA^ANA^SOFIA||19851203|F||...
OBR|1|ORD001|LAB001|85025^CBC^LN|||20240121120000|20240121125000||...
OBX|1|NM|WBC^White Blood Count^LN|1|7.5|10*3/uL|4.0-11.0|N|||F|||
OBX|2|NM|RBC^Red Blood Count^LN|2|4.2|10*6/uL|3.8-5.2|N|||F|||
```

## 🏗️ Arquitectura

```
app.py
├── OAuth 2.0 Authentication
│   ├── Token endpoint (/oauth/token)
│   └── JWT validation middleware
├── HL7 Message Processing
│   ├── Parser (MSH, PID, PV1, OBR, OBX segments)
│   ├── Validator (structure and content)
│   └── Storage (in-memory for testing)
├── REST API Endpoints
│   ├── Process (/hl7/process)
│   ├── Validate (/hl7/validate)
│   ├── Retrieve (/hl7/messages/{id})
│   └── List (/hl7/messages)
└── Health Monitoring
    └── Health check (/health)
```

### Clase HL7Message

```python
class HL7Message:
    def __init__(self, message_text):
        self.raw_message = message_text
        self.segments = []
        self.message_type = None
        self.control_id = None
        self.timestamp = datetime.utcnow()
        self.errors = []
    
    def _parse_message(self):
        # Parsing logic
    
    def _parse_segment(self, segment_line):
        # Segment parsing logic
    
    def validate(self):
        # Validation logic
    
    def to_dict(self):
        # Serialization logic
```

## ⚙️ Configuración

### Variables de Entorno (.env)

```bash
# Seguridad
SECRET_KEY=tu-clave-secreta-hl7
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=1

# OAuth 2.0
CLIENT_ID=hl7-test-client
CLIENT_SECRET=tu-client-secret

# Servidor
HOST=0.0.0.0
PORT=8081
DEBUG=True

# HL7
HL7_VERSION=2.5
MAX_MESSAGE_SIZE=10485760  # 10MB
```

## 🐳 Docker

```bash
# Construir imagen
docker build -t hl7-message-processor .

# Ejecutar contenedor
docker run -p 8081:8081 -e SECRET_KEY=mi-clave-secreta hl7-message-processor
```

## 🔒 Seguridad

### Características de Seguridad

- 🔐 **OAuth 2.0** con JWT tokens
- 📝 **Validación** estricta de mensajes
- 🛡️ **Sanitización** de input
- 📊 **Auditoría** de procesamiento
- 🚫 **Rate limiting** (via nginx)
- 🔍 **Logging** de seguridad

### Validaciones de Seguridad

1. **Estructura de mensaje**: MSH segment requerido
2. **Tamaño máximo**: Limitado por MAX_MESSAGE_SIZE
3. **Caracteres especiales**: Sanitización de input
4. **Control ID**: Validación de formato
5. **Message type**: Verificación de tipos soportados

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
  "service": "HL7 Message Processor",
  "version": "1.0.0",
  "processed_messages": 42
}
```

### Estadísticas

Puedes obtener estadísticas mediante:

```bash
GET /hl7/messages?status=success&limit=1000
GET /hl7/messages?status=error&limit=1000
```

## 🐛 Resolución de Problemas

### Errores Comunes

1. **Parse Error**
   ```json
   {
     "status": "error",
     "validation_errors": ["Parse error: Invalid segment"]
   }
   ```
   - Verificar formato de segmentos
   - Verificar separadores de campo (|)

2. **Missing MSH Segment**
   ```json
   {
     "validation_errors": ["Missing required MSH (Message Header) segment"]
   }
   ```
   - Todo mensaje HL7 debe comenzar con MSH

3. **Invalid Message Type**
   ```json
   {
     "validation_errors": ["Unable to determine message type"]
   }
   ```
   - Verificar campo MSH.9 (Message Type)

### Debug

```bash
# Habilitar debug mode
DEBUG=True python app.py
```

Esto mostrará:
- 🔍 Parsing detallado
- 📋 Estructura de segmentos
- ⚠️ Warnings de validación
- 🐛 Stack traces completos

## 📚 Referencias

- [HL7 v2.5 Standard](https://www.hl7.org/implement/standards/product_brief.cfm?product_id=144)
- [HL7 Segment Definitions](https://hl7-definition.caristix.com/v2/HL7v2.5/Segments)
- [Integration Patterns](https://www.enterpriseintegrationpatterns.com/)
- [OAuth 2.0 RFC](https://tools.ietf.org/html/rfc6749)

---

📧 **Procesamiento seguro de mensajes HL7 para sistemas de salud**