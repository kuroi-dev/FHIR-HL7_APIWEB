#!/usr/bin/env python3
"""
HL7 Message Processor Testing Client - OAuth 2.0 Authentication and HL7 Message Testing
"""

import requests
import json
from datetime import datetime
from typing import Dict, Any, Optional, List

class HL7TestClient:
    def __init__(self, base_url: str = "http://localhost:8081"):
        self.base_url = base_url
        self.token = None
        self.session = requests.Session()
    
    def authenticate(self, client_id: str = "hl7-test-client", client_secret: str = "test-secret") -> bool:
        """Get OAuth 2.0 access token"""
        token_url = f"{self.base_url}/oauth/token"
        
        data = {
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret
        }
        
        try:
            response = requests.post(token_url, json=data)
            response.raise_for_status()
            
            token_data = response.json()
            self.token = token_data["access_token"]
            
            # Set authorization header for future requests
            self.session.headers.update({
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            })
            
            print(f"✅ Authentication successful! Token expires in {token_data.get('expires_in')} seconds")
            return True
            
        except requests.RequestException as e:
            print(f"❌ Authentication failed: {e}")
            return False
    
    def process_message(self, hl7_message: str, as_json: bool = True) -> Optional[Dict[str, Any]]:
        """Process HL7 message"""
        try:
            if as_json:
                response = self.session.post(
                    f"{self.base_url}/hl7/process", 
                    json={"message": hl7_message}
                )
            else:
                # Send raw HL7 message
                headers = dict(self.session.headers)
                headers["Content-Type"] = "text/plain"
                response = requests.post(
                    f"{self.base_url}/hl7/process",
                    data=hl7_message,
                    headers=headers
                )
            
            return response.json()
            
        except requests.RequestException as e:
            print(f"❌ Failed to process message: {e}")
            return None
    
    def validate_message(self, hl7_message: str) -> Optional[Dict[str, Any]]:
        """Validate HL7 message without processing"""
        try:
            response = self.session.post(
                f"{self.base_url}/hl7/validate", 
                json={"message": hl7_message}
            )
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            print(f"❌ Failed to validate message: {e}")
            return None
    
    def get_processed_message(self, process_id: str) -> Optional[Dict[str, Any]]:
        """Get processed message details"""
        try:
            response = self.session.get(f"{self.base_url}/hl7/messages/{process_id}")
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            print(f"❌ Failed to get processed message: {e}")
            return None
    
    def list_messages(self, limit: int = 10, status: str = None) -> Optional[Dict[str, Any]]:
        """List processed messages"""
        try:
            params = {"limit": limit}
            if status:
                params["status"] = status
            
            response = self.session.get(f"{self.base_url}/hl7/messages", params=params)
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            print(f"❌ Failed to list messages: {e}")
            return None
    
    def health_check(self) -> Optional[Dict[str, Any]]:
        """Check server health"""
        try:
            response = requests.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"❌ Health check failed: {e}")
            return None

# Sample HL7 Messages for testing
SAMPLE_MESSAGES = {
    "ADT_A01": """MSH|^~\&|SENDING_APPLICATION|SENDING_FACILITY|RECEIVING_APPLICATION|RECEIVING_FACILITY|20240121120000||ADT^A01|12345|P|2.5
EVN|A01|20240121120000|||^SMITH^JOHN
PID|1|123456|123456^^^HOSPITAL^MR||PÉREZ^JUAN^MIGUEL||19900515|M|||123 MAIN ST^^CITY^STATE^12345||(555)555-1234|||S||987654321|||||||||||20240121120000
NK1|1|PÉREZ^MARIA^||SPOUSE|123 MAIN ST^^CITY^STATE^12345|(555)555-5678
PV1|1|I|WARD^ROOM^BED|E|||^DOCTOR^ATTENDING|||MED|||A|||^DOCTOR^ATTENDING|INP|2|||||||||||||||||||||20240121120000""",
    
    "ORU_R01": """MSH|^~\&|LAB|HOSPITAL|EMR|HOSPITAL|20240121130000||ORU^R01^ORU_R01|MSG001|P|2.5
PID|1|987654|987654^^^HOSPITAL^MR||GARCÍA^ANA^SOFIA||19851203|F|||456 OAK ST^^CITY^STATE^67890||(555)555-9876|||M||12345678|||||||||||20240121130000
OBR|1|ORD001|LAB001|85025^CBC^LN|||20240121120000|20240121125000|||||||||^DOCTOR^ORDERING||||||20240121130000||F|||^DOCTOR^ORDERING
OBX|1|NM|WBC^White Blood Count^LN|1|7.5|10*3/uL|4.0-11.0|N|||F|||20240121125000
OBX|2|NM|RBC^Red Blood Count^LN|2|4.2|10*6/uL|3.8-5.2|N|||F|||20240121125000
OBX|3|NM|HGB^Hemoglobin^LN|3|13.5|g/dL|12.0-16.0|N|||F|||20240121125000""",
    
    "INVALID_MESSAGE": """INVALID|MESSAGE|FORMAT
MISSING^PROPER^STRUCTURE"""
}

def run_hl7_tests():
    """Run comprehensive HL7 message processing tests"""
    print("🏥 Starting HL7 Message Processor Tests...")
    print("=" * 50)
    
    client = HL7TestClient()
    
    # Health check
    print("📋 Health Check")
    health = client.health_check()
    if health:
        print(f"   Status: {health.get('status')}")
        print(f"   Service: {health.get('service')}")
        print(f"   Processed Messages: {health.get('processed_messages', 0)}")
    
    # Authenticate
    print("\n🔐 Authentication")
    if not client.authenticate():
        print("❌ Cannot proceed without authentication")
        return
    
    processed_ids = []
    
    # Test ADT^A01 message (Patient Admission)
    print("\n👤 Processing ADT^A01 (Patient Admission)")
    result = client.process_message(SAMPLE_MESSAGES["ADT_A01"])
    if result:
        print(f"   Process ID: {result.get('process_id')}")
        print(f"   Status: {result.get('status')}")
        print(f"   Message Type: {result.get('message_type')}")
        print(f"   Control ID: {result.get('control_id')}")
        print(f"   Segments: {result.get('segments_count')}")
        if result.get('validation_errors'):
            print(f"   Validation Errors: {result['validation_errors']}")
        processed_ids.append(result.get('process_id'))
    
    # Test ORU^R01 message (Lab Results)
    print("\n📈 Processing ORU^R01 (Lab Results)")
    result = client.process_message(SAMPLE_MESSAGES["ORU_R01"])
    if result:
        print(f"   Process ID: {result.get('process_id')}")
        print(f"   Status: {result.get('status')}")
        print(f"   Message Type: {result.get('message_type')}")
        print(f"   Control ID: {result.get('control_id')}")
        print(f"   Segments: {result.get('segments_count')}")
        processed_ids.append(result.get('process_id'))
    
    # Test invalid message
    print("\n❌ Processing Invalid Message")
    result = client.process_message(SAMPLE_MESSAGES["INVALID_MESSAGE"])
    if result:
        print(f"   Process ID: {result.get('process_id')}")
        print(f"   Status: {result.get('status')}")
        print(f"   Validation Errors: {len(result.get('validation_errors', []))}")
        for error in result.get('validation_errors', []):
            print(f"     - {error}")
    
    # Test validation endpoint
    print("\n✅ Validating HL7 Message")
    validation_result = client.validate_message(SAMPLE_MESSAGES["ADT_A01"])
    if validation_result:
        print(f"   Valid: {validation_result.get('valid')}")
        print(f"   Message Type: {validation_result.get('message_type')}")
        print(f"   Segments: {validation_result.get('segments_count')}")
        if not validation_result.get('valid'):
            print(f"   Errors: {validation_result.get('validation_errors')}")
    
    # Get details of first processed message
    if processed_ids:
        print(f"\n🔍 Getting Details for Process ID: {processed_ids[0]}")
        details = client.get_processed_message(processed_ids[0])
        if details:
            print(f"   Processed At: {details.get('processed_at')}")
            print(f"   Status: {details.get('status')}")
            message_info = details.get('message', {})
            print(f"   Message Type: {message_info.get('message_type')}")
            print(f"   Segments: {len(message_info.get('segments', []))}")
    
    # List all processed messages
    print("\n📋 Listing Processed Messages")
    messages_list = client.list_messages(limit=5)
    if messages_list:
        print(f"   Total Messages: {messages_list.get('total')}")
        for msg in messages_list.get('messages', []):
            print(f"   - ID: {msg.get('id')[:8]}... | Type: {msg.get('message', {}).get('message_type')} | Status: {msg.get('status')}")
    
    # Test raw message sending
    print("\n📨 Sending Raw HL7 Message")
    raw_result = client.process_message(SAMPLE_MESSAGES["ADT_A01"], as_json=False)
    if raw_result:
        print(f"   Raw message processed successfully")
        print(f"   Process ID: {raw_result.get('process_id')}")
    
    print("\n✅ HL7 Message Processor Tests completed!")

if __name__ == "__main__":
    run_hl7_tests()