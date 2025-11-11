#!/usr/bin/env python3
"""
CredainRWA Backend API Tests
Comprehensive test suite for the CredainRWA Stage 1.5 API endpoints.

This test suite covers:
- API authentication and authorization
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
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from main import app, SensorData, AssetData
import csv

# Test configuration
API_KEY = "TEST_CREDAINRWA_KEY_123"
INVALID_API_KEY = "INVALID_KEY_123"
BASE_URL = "http://127.0.0.1:8000"

# Sample test data
VALID_SENSOR_DATA = {
    "partner": "Kisosen Energy",
    "CredainRWAId": "KISOSEN-001",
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

INVALID_SENSOR_DATA_MISSING_FIELDS = {
    "partner": "Test Partner",
    "value": 100.0
    # Missing required fields
}

INVALID_SENSOR_DATA_WRONG_TYPES = {
    "partner": "Test Partner",
    "CredainRWAId": "TEST-001",
    "facilityId": "TEST-FACILITY-01",
    "assetId": "TEST-ASSET-01",
    "sensorId": "TEST-SENSOR-01",
    "measurementType": "test_measurement",
    "unit": "test",
    "value": "not_a_number",  # Should be float
    "periodStart": "2025-11-06T00:00:00Z",
    "periodEnd": "2025-11-06T01:00:00Z",
    "metadata": {"sourceSystem": "TEST"}
}

class TestCredainRWAApi:
    """Test suite for CredainRWA API endpoints."""

    def setup_method(self):
        """Set up test environment before each test."""
        self.client = TestClient(app)
        # Create temporary directories for test data
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.temp_dir, "data")
        self.logs_dir = os.path.join(self.temp_dir, "logs")
        os.makedirs(self.data_dir)
        os.makedirs(self.logs_dir)

        # Initialize empty database and ledger
        self.db_file = os.path.join(self.data_dir, "db.json")
        self.ledger_file = os.path.join(self.data_dir, "ledger.csv")
        self.log_file = os.path.join(self.logs_dir, "test_api.log")
        
        with open(self.db_file, 'w') as f:
            json.dump({"assets": {}}, f)

        with open(self.ledger_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "LedgerCode", "Asset", "Value", "Unit"])

        # Monkey patch the file paths in main.py
        import main
        main.DB_FILE = self.db_file
        main.LEDGER_FILE = self.ledger_file
        # Note: LOG_FILE patching would require more complex setup, skipping for now

    def teardown_method(self):
        """Clean up after each test."""
        # Clean up temporary files
        import shutil
        shutil.rmtree(self.temp_dir)

    def test_root_endpoint(self):
        """Test the root endpoint returns welcome message."""
        print("🧪 Testing root endpoint...")
        response = self.client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "CredainRWA" in data["hello"]
        assert "Stage 1.5" in data["hello"]
        print("✅ Root endpoint test passed")

    def test_missing_auth_header(self):
        """Test API rejects requests without Authorization header."""
        print("🧪 Testing missing authentication...")
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA)
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        assert "error" in data["detail"]
        assert data["detail"]["error"] == "Unauthorized"
        print("✅ Missing auth test passed")

    def test_invalid_auth_header(self):
        """Test API rejects requests with invalid Authorization header."""
        print("🧪 Testing invalid authentication...")
        headers = {"Authorization": "InvalidFormat"}
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        assert response.status_code == 401
        print("✅ Invalid auth test passed")

    def test_wrong_api_key(self):
        """Test API rejects requests with wrong API key."""
        print("🧪 Testing wrong API key...")
        headers = {"Authorization": f"Bearer {INVALID_API_KEY}"}
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        assert response.status_code == 401
        print("✅ Wrong API key test passed")

    def test_valid_auth_but_missing_fields(self):
        """Test API rejects valid auth but invalid data (missing required fields)."""
        print("🧪 Testing valid auth with missing required fields...")
        headers = {"Authorization": f"Bearer {API_KEY}"}
        response = self.client.post("/intake/test", json=INVALID_SENSOR_DATA_MISSING_FIELDS, headers=headers)
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        assert "Missing required fields" in data["error"]
        print("✅ Missing fields test passed")

    def test_valid_auth_but_wrong_data_types(self):
        """Test API rejects valid auth but invalid data types."""
        print("🧪 Testing valid auth with wrong data types...")
        headers = {"Authorization": f"Bearer {API_KEY}"}
        response = self.client.post("/intake/test", json=INVALID_SENSOR_DATA_WRONG_TYPES, headers=headers)
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        print("✅ Wrong data types test passed")

    def test_successful_data_ingestion_first_asset(self):
        """Test successful data ingestion for first-time asset registration."""
        print("🧪 Testing successful first asset registration...")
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
        assert "lastReading" in data
        assert data["lastReading"]["value"] == 482.3

        # Verify file persistence
        with open(self.db_file, 'r') as f:
            db_data = json.load(f)
            assert "OILFIELD-DELTA-01" in db_data["assets"]

        # Verify ledger entry
        with open(self.ledger_file, 'r') as f:
            lines = f.readlines()
            assert len(lines) == 2  # Header + 1 entry
            assert "Kisosen Energy Asset" in lines[1]

        print("✅ First asset registration test passed")

    def test_asset_update_same_facility(self):
        """Test asset update when same facility sends data again."""
        print("🧪 Testing asset update for existing facility...")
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

        # Verify ledger has two entries
        with open(self.ledger_file, 'r') as f:
            lines = f.readlines()
            assert len(lines) == 3  # Header + 2 entries

        print("✅ Asset update test passed")

    def test_different_facility_creates_new_asset(self):
        """Test that different facilities create separate assets."""
        print("🧪 Testing multiple facilities create separate assets...")
        headers = {"Authorization": f"Bearer {API_KEY}"}

        # First facility
        response1 = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        assert response1.status_code == 200

        # Second facility
        data2 = VALID_SENSOR_DATA.copy()
        data2["facilityId"] = "OILFIELD-EAGLE-09"
        data2["CredainRWAId"] = "TRANSCENDENCE-001"
        data2["partner"] = "Transcendence USA"
        response2 = self.client.post("/intake/test", json=data2, headers=headers)
        assert response2.status_code == 200

        # Verify both assets in database
        with open(self.db_file, 'r') as f:
            db_data = json.load(f)
            assert "OILFIELD-DELTA-01" in db_data["assets"]
            assert "OILFIELD-EAGLE-09" in db_data["assets"]
            assert db_data["assets"]["OILFIELD-DELTA-01"]["assetName"] == "Kisosen Energy Asset"
            assert db_data["assets"]["OILFIELD-EAGLE-09"]["assetName"] == "Transcendence USA Asset"

        print("✅ Multiple facilities test passed")

    def test_edge_case_zero_value(self):
        """Test handling of zero sensor values."""
        print("🧪 Testing zero value handling...")
        headers = {"Authorization": f"Bearer {API_KEY}"}
        data = VALID_SENSOR_DATA.copy()
        data["value"] = 0.0

        response = self.client.post("/intake/test", json=data, headers=headers)
        assert response.status_code == 200
        result = response.json()
        assert result["utilization"] == 0.0  # 0/600 * 100 = 0
        print("✅ Zero value test passed")

    def test_edge_case_high_value(self):
        """Test handling of very high sensor values."""
        print("🧪 Testing high value handling...")
        headers = {"Authorization": f"Bearer {API_KEY}"}
        data = VALID_SENSOR_DATA.copy()
        data["value"] = 10000.0

        response = self.client.post("/intake/test", json=data, headers=headers)
        assert response.status_code == 200
        result = response.json()
        assert result["utilization"] == 1666.67  # 10000/600 * 100 = 1666.67
        print("✅ High value test passed")

    def test_ledger_persistence_format(self):
        """Test that ledger entries have correct format."""
        print("🧪 Testing ledger format...")
        headers = {"Authorization": f"Bearer {API_KEY}"}
        response = self.client.post("/intake/test", json=VALID_SENSOR_DATA, headers=headers)
        assert response.status_code == 200

        with open(self.ledger_file, 'r') as f:
            reader = csv.DictReader(f)
            entries = list(reader)
            assert len(entries) == 1

            entry = entries[0]
            required_columns = ["Timestamp", "LedgerCode", "Asset", "Value", "Unit"]
            for col in required_columns:
                assert col in entry

            assert entry["Asset"] == "Kisosen Energy Asset"
            assert entry["Value"] == "482.3"
            assert entry["Unit"] == "kW"
            assert "AFC-" in entry["LedgerCode"]  # Should start with AFC-

        print("✅ Ledger format test passed")

if __name__ == "__main__":
    print("🚀 Running CredainRWA Backend API Tests...")
    print("=" * 50)

    # Run tests manually if not using pytest
    test_instance = TestCredainRWAApi()

    try:
        test_instance.setup_method()
        test_instance.test_root_endpoint()
        test_instance.test_missing_auth_header()
        test_instance.test_invalid_auth_header()
        test_instance.test_wrong_api_key()
        test_instance.test_valid_auth_but_missing_fields()
        test_instance.test_valid_auth_but_wrong_data_types()
        test_instance.test_successful_data_ingestion_first_asset()
        test_instance.test_asset_update_same_facility()
        test_instance.test_different_facility_creates_new_asset()
        test_instance.test_edge_case_zero_value()
        test_instance.test_edge_case_high_value()
        test_instance.test_ledger_persistence_format()
        test_instance.teardown_method()

        print("=" * 50)
        print("🎉 All backend API tests passed successfully!")

    except Exception as e:
        print(f"❌ Test failed: {e}")
        test_instance.teardown_method()