#!/usr/bin/env python3
"""
CredainRWA Backend API Tests
Comprehensive test suite for the CredainRWA Stage 1.5 API endpoints.

This test suite covers:
- API authentication and authorization
- Company and device registration
- Data validation and error handling
- Mock 818Agent enrichment functionality
- File persistence (database and ledger)
- Asset registration and updates
- Edge cases and error scenarios

Run with: python -m pytest tests/test_api.py -v
"""

import pytest
import json
import os
import shutil
import tempfile
from fastapi.testclient import TestClient

# Import after path setup
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app

# Test configuration
API_KEY = "TEST_CREDAINRWA_KEY_123"
INVALID_API_KEY = "INVALID_KEY_123"

# Sample test data - Updated with company_id (required field)
VALID_SENSOR_DATA = {
    "partner": "Kisosen Energy",
    "CredainRWAId": "KISOSEN-001",
    "company_id": "COMP-KISOSEN-001",
    "facilityId": "OILFIELD-DELTA-01",
    "assetId": "MICROGRID-GENSET-01",
    "sensorId": "GENSET-POWER-01",
    "measurementType": "power_output_kw",
    "unit": "kW",
    "value": 482.3,
    "periodStart": "2025-11-06T00:00:00Z",
    "periodEnd": "2025-11-06T01:00:00Z",
    "metadata": {
        "sourceSystem": "SCADA",
        "quality": "GOOD"
    }
}

VALID_REGISTRATION_DATA = {
    "companies": [
        {"name": "Test Company", "description": "A test company"}
    ],
    "devices": [
        {
            "company_name": "Test Company",
            "device_id": "TEST-DEVICE-01",
            "device_type": "Generator",
            "facility_id": "TEST-FACILITY-01"
        }
    ]
}


class TestCredainRWAApi:
    """Test suite for CredainRWA API endpoints."""

    @pytest.fixture(autouse=True)
    def setup_method(self):
        """Set up test environment before each test."""
        self.client = TestClient(app)
        # Create temporary directories for test data
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.temp_dir, "data")
        self.ledgers_dir = os.path.join(self.data_dir, "ledgers")
        os.makedirs(self.ledgers_dir)

        # Initialize empty database
        self.db_file = os.path.join(self.data_dir, "db.json")
        with open(self.db_file, 'w') as f:
            json.dump({"companies": {}, "assets": {}}, f)

        # Monkey patch the file paths in main.py
        import main
        self.original_db_file = main.DB_FILE
        self.original_ledger_dir = main.LEDGER_DIR
        main.DB_FILE = self.db_file
        main.LEDGER_DIR = self.ledgers_dir
        
        yield
        
        # Cleanup
        main.DB_FILE = self.original_db_file
        main.LEDGER_DIR = self.original_ledger_dir
        shutil.rmtree(self.temp_dir)

    def test_root_endpoint(self):
        """Test the root endpoint returns welcome message."""
        response = self.client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "CredainRWA" in data["hello"]

    def test_missing_auth_header(self):
        """Test API rejects requests without Authorization header."""
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA)
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        assert data["detail"]["error"] == "Unauthorized"

    def test_invalid_auth_header(self):
        """Test API rejects requests with invalid Authorization header."""
        headers = {"Authorization": "InvalidFormat"}
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        assert response.status_code == 401

    def test_wrong_api_key(self):
        """Test API rejects requests with wrong API key."""
        headers = {"Authorization": f"Bearer {INVALID_API_KEY}"}
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        assert response.status_code == 401

    def test_missing_required_fields(self):
        """Test API rejects data with missing required fields."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        incomplete_data = {
            "partner": "Test Partner",
            "value": 100.0
            # Missing required fields
        }
        response = self.client.post("/intake/test", json=incomplete_data, headers=headers)
        assert response.status_code == 422  # Pydantic validation error

    def test_successful_data_ingestion(self):
        """Test successful data ingestion and enrichment."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)

        assert response.status_code == 200
        data = response.json()

        # Verify response structure
        required_fields = ["assetName", "ledgerCode", "tokenId", "siteName", "facilityId",
                          "latitude", "longitude", "utilization", "sensorType", "lastReading"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

        # Verify enrichment
        assert data["assetName"] == "Kisosen Energy Asset"
        assert data["facilityId"] == "OILFIELD-DELTA-01"
        assert data["company_id"] == "COMP-KISOSEN-001"
        assert "lastReading" in data
        assert data["lastReading"]["value"] == 482.3

    def test_asset_update_same_facility(self):
        """Test asset update when same facility sends data again."""
        headers = {"Authorization": f"Bearer {API_KEY}"}

        # First submission
        response1 = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        assert response1.status_code == 200

        # Second submission with different value
        updated_data = VALID_SENSOR_DATA.copy()
        updated_data["value"] = 500.0
        response2 = self.client.post("/intake/test", json=updated_data, headers=headers)
        assert response2.status_code == 200

        data2 = response2.json()
        # Utilization should be updated (500/600 * 100 = 83.33)
        assert abs(data2["utilization"] - 83.33) < 0.01

    def test_bulk_registration(self):
        """Test bulk company and device registration."""
        response = self.client.post("/register/bulk", json=VALID_REGISTRATION_DATA)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["companies_registered"] == 1
        assert data["devices_registered"] == 1
        assert "Registered" in data["message"]

    def test_list_companies(self):
        """Test listing registered companies."""
        # First register a company
        self.client.post("/register/bulk", json=VALID_REGISTRATION_DATA)
        
        # Then list companies
        response = self.client.get("/companies")
        assert response.status_code == 200
        data = response.json()
        
        assert data["count"] >= 1
        assert len(data["companies"]) >= 1
        assert any(c["name"] == "Test Company" for c in data["companies"])

    def test_list_devices(self):
        """Test listing registered devices."""
        # First register devices
        self.client.post("/register/bulk", json=VALID_REGISTRATION_DATA)
        
        # Then list devices
        response = self.client.get("/devices")
        assert response.status_code == 200
        data = response.json()
        
        assert data["count"] >= 1
        assert any(d["device_id"] == "TEST-DEVICE-01" for d in data["devices"])

    def test_get_company_assets(self):
        """Test getting assets for a specific company."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        
        # Submit data to create an asset
        self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        
        # Get company assets
        response = self.client.get(f"/companies/COMP-KISOSEN-001/assets")
        assert response.status_code == 200
        data = response.json()
        
        assert data["company_id"] == "COMP-KISOSEN-001"
        assert data["count"] >= 1

    def test_get_all_assets(self):
        """Test getting all tokenized assets."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        
        # Submit data to create an asset
        self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        
        # Get all assets
        response = self.client.get("/assets")
        assert response.status_code == 200
        data = response.json()
        
        assert data["count"] >= 1
        assert len(data["assets"]) >= 1

    def test_bulk_intake(self):
        """Test bulk sensor data intake."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        
        bulk_data = [VALID_SENSOR_DATA, {
            **VALID_SENSOR_DATA,
            "facilityId": "OILFIELD-DELTA-02",
            "value": 300.5
        }]
        
        response = self.client.post("/intake/bulk", json=bulk_data, headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert data["count"] == 2
        assert len(data["assets"]) == 2

    def test_edge_case_zero_value(self):
        """Test handling of zero sensor values."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        data = VALID_SENSOR_DATA.copy()
        data["value"] = 0.0
        data["facilityId"] = "ZERO-FACILITY-01"

        response = self.client.post("/intake/test", json=data, headers=headers)
        assert response.status_code == 200
        result = response.json()
        assert result["utilization"] == 0.0

    def test_edge_case_high_value(self):
        """Test handling of very high sensor values."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        data = VALID_SENSOR_DATA.copy()
        data["value"] = 10000.0
        data["facilityId"] = "HIGH-FACILITY-01"

        response = self.client.post("/intake/test", json=data, headers=headers)
        assert response.status_code == 200
        result = response.json()
        # 10000/600 * 100 = 1666.67
        assert abs(result["utilization"] - 1666.67) < 0.01

    def test_company_not_found(self):
        """Test getting assets for non-existent company."""
        response = self.client.get("/companies/COMP-NONEXISTENT-999/assets")
        assert response.status_code == 404

    def test_ledger_creation(self):
        """Test that ledger file is created for company."""
        headers = {"Authorization": f"Bearer {API_KEY}"}
        
        # Submit data
        self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        
        # Check ledger file exists
        ledger_file = os.path.join(self.ledgers_dir, "COMP-KISOSEN-001.csv")
        assert os.path.exists(ledger_file)
        
        # Check ledger content
        with open(ledger_file, 'r') as f:
            content = f.read()
            assert "LedgerCode" in content  # Header
            assert "Kisosen Energy Asset" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])