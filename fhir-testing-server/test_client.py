#!/usr/bin/env python3
"""
FHIR Testing Client - OAuth 2.0 Authentication and FHIR Resource Testing
"""

import requests
import json
from datetime import datetime
from typing import Dict, Any, Optional

class FHIRTestClient:
    def __init__(self, base_url: str = "http://localhost:8080"):
        self.base_url = base_url
        self.token = None
        self.session = requests.Session()
    
    def authenticate(self, client_id: str = "fhir-test-client", client_secret: str = "test-secret") -> bool:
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
    
    def get_capability_statement(self) -> Optional[Dict[str, Any]]:
        """Get FHIR CapabilityStatement"""
        try:
            response = requests.get(f"{self.base_url}/fhir/metadata")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"❌ Failed to get capability statement: {e}")
            return None
    
    def create_patient(self, patient_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a new Patient resource"""
        try:
            response = self.session.post(f"{self.base_url}/fhir/Patient", json=patient_data)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"❌ Failed to create patient: {e}")
            return None
    
    def get_patient(self, patient_id: str) -> Optional[Dict[str, Any]]:
        """Get Patient by ID"""
        try:
            response = self.session.get(f"{self.base_url}/fhir/Patient/{patient_id}")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"❌ Failed to get patient: {e}")
            return None
    
    def search_patients(self, **params) -> Optional[Dict[str, Any]]:
        """Search Patients"""
        try:
            response = self.session.get(f"{self.base_url}/fhir/Patient", params=params)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"❌ Failed to search patients: {e}")
            return None
    
    def create_observation(self, observation_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a new Observation resource"""
        try:
            response = self.session.post(f"{self.base_url}/fhir/Observation", json=observation_data)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"❌ Failed to create observation: {e}")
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

def run_fhir_tests():
    """Run comprehensive FHIR API tests"""
    print("🏥 Starting FHIR API Tests...")
    print("=" * 50)
    
    client = FHIRTestClient()
    
    # Health check
    print("📋 Health Check")
    health = client.health_check()
    if health:
        print(f"   Status: {health.get('status')}")
        print(f"   Service: {health.get('service')}")
    
    # Get capability statement
    print("\n📊 Capability Statement")
    capability = client.get_capability_statement()
    if capability:
        print(f"   FHIR Version: {capability.get('fhirVersion')}")
        print(f"   Resources: {len(capability.get('rest', [{}])[0].get('resource', []))}")
    
    # Authenticate
    print("\n🔐 Authentication")
    if not client.authenticate():
        print("❌ Cannot proceed without authentication")
        return
    
    # Create test patient
    print("\n👤 Creating Patient")
    patient_data = {
        "resourceType": "Patient",
        "name": [{
            "use": "official",
            "given": ["Juan"],
            "family": "Pérez"
        }],
        "gender": "male",
        "birthDate": "1990-05-15",
        "active": True,
        "telecom": [{
            "system": "email",
            "value": "juan.perez@email.com",
            "use": "home"
        }]
    }
    
    patient = client.create_patient(patient_data)
    if patient:
        patient_id = patient.get('id')
        print(f"   Created Patient ID: {patient_id}")
        print(f"   Name: {patient['name'][0]['given'][0]} {patient['name'][0]['family']}")
        
        # Get the patient back
        print("\n🔍 Getting Patient")
        retrieved_patient = client.get_patient(patient_id)
        if retrieved_patient:
            print(f"   Retrieved Patient: {retrieved_patient['name'][0]['given'][0]} {retrieved_patient['name'][0]['family']}")
        
        # Create observation for this patient
        print("\n📈 Creating Observation")
        observation_data = {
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
                "reference": f"Patient/{patient_id}"
            },
            "effectiveDateTime": datetime.utcnow().isoformat() + "Z",
            "valueQuantity": {
                "value": 70.5,
                "unit": "kg",
                "system": "http://unitsofmeasure.org",
                "code": "kg"
            }
        }
        
        observation = client.create_observation(observation_data)
        if observation:
            print(f"   Created Observation ID: {observation.get('id')}")
            print(f"   Value: {observation['valueQuantity']['value']} {observation['valueQuantity']['unit']}")
    
    # Search patients
    print("\n🔍 Searching Patients")
    search_results = client.search_patients(name="Juan")
    if search_results:
        total = search_results.get('total', 0)
        print(f"   Found {total} patients matching 'Juan'")
        for entry in search_results.get('entry', []):
            patient = entry['resource']
            print(f"   - {patient['name'][0]['given'][0]} {patient['name'][0]['family']} (ID: {patient['id']})")
    
    print("\n✅ FHIR API Tests completed!")

if __name__ == "__main__":
    run_fhir_tests()