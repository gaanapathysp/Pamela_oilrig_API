#!/usr/bin/env python3
"""
CredainRWA Frontend Tests using Playwright
Comprehensive test suite for the CredainRWA dashboard and live feed functionality.

This test suite covers:
- Dashboard loading and initial state
- Live feed simulation controls
- Data submission and API integration
- Dashboard updates and data display
- Error handling scenarios
- UI responsiveness and user interactions

Prerequisites:
- pip install pytest-playwright
- playwright install

Run with: python -m pytest tests/test_frontend.py -v --browser chromium
"""

import pytest
import json
import time
from pathlib import Path
from playwright.sync_api import Page, expect

# Test configuration
BASE_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "file://" + str(Path(__file__).parent.parent / "index.html")
API_KEY = "TEST_CREDAINRWA_KEY_123"

class TestCredainRWAFrontend:
    """Test suite for CredainRWA frontend functionality."""

    def test_dashboard_initial_load(self, page: Page):
        """Test that dashboard loads with correct initial state."""
        print("🧪 Testing dashboard initial load...")

        # Load the frontend
        page.goto(FRONTEND_URL)

        # Check page title
        expect(page).to_have_title("CredainRWA - Data Feed Simulator (Stage 1.5)")

        # Check header
        header = page.locator("h1").first
        expect(header).to_contain_text("CredainRWA")
        expect(header).to_contain_text("Data Feed Simulator")

        # Check live indicator
        live_indicator = page.locator("#live-indicator-text")
        expect(live_indicator).to_have_text("OFFLINE")

        # Check dashboard title
        dashboard_title = page.locator("h2").nth(1)  # Second h2 is the dashboard
        expect(dashboard_title).to_have_text("CredainRWA Asset Dashboard")

        # Check initial field count
        field_count = page.locator("#dashboard-fields")
        expect(field_count).to_have_text("0")

        # Check all dashboard fields are empty/initial
        dashboard_fields = [
            "dash-assetName", "dash-ledgerCode", "dash-msClass", "dash-masterTitleId",
            "dash-tokenId", "dash-siteName", "dash-facilityId", "dash-latitude",
            "dash-longitude", "dash-utilization", "dash-sensorType", "dash-apiStatus"
        ]

        for field_id in dashboard_fields:
            field = page.locator(f"#{field_id}")
            expect(field).to_have_text("-")

        print("✅ Dashboard initial load test passed")

    def test_feed_controls_initial_state(self, page: Page):
        """Test that feed controls are in correct initial state."""
        print("🧪 Testing feed controls initial state...")

        page.goto(FRONTEND_URL)

        # Check buttons
        start_btn = page.locator("#start-btn")
        pause_btn = page.locator("#pause-btn")
        reset_btn = page.locator("#reset-btn")

        expect(start_btn).to_be_enabled()
        expect(pause_btn).to_be_disabled()
        expect(reset_btn).to_be_enabled()

        # Check speed select
        speed_select = page.locator("#speed-select")
        expect(speed_select).to_have_value("2000")  # Default 1x speed

        # Check feed log
        feed_log = page.locator("#feed-log")
        expect(feed_log).to_contain_text("Press \"Start Feed\" to begin the simulation")

        print("✅ Feed controls initial state test passed")

    def test_dashboard_data_update_simulation(self, page: Page):
        """Test dashboard updates when data is simulated."""
        print("🧪 Testing dashboard data update simulation...")

        # Mock the fetch API to return test data
        test_response = {
            "assetName": "Test Energy Asset",
            "ledgerCode": "AFC-12345",
            "msClass": "M2",
            "masterTitleId": "TC-TRANS-67890",
            "tokenId": "TEST123ABC",
            "siteName": "Test Facility Site",
            "facilityId": "TEST-FACILITY-01",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "utilization": 75.5,
            "sensorType": "Power",
            "lastReading": {
                "partner": "Test Partner",
                "CredainRWAId": "TEST-001",
                "facilityId": "TEST-FACILITY-01",
                "assetId": "TEST-ASSET-01",
                "sensorId": "TEST-SENSOR-01",
                "measurementType": "power_output_kw",
                "unit": "kW",
                "value": 453.0,
                "periodStart": "2025-11-11T00:00:00Z",
                "periodEnd": "2025-11-11T01:00:00Z",
                "metadata": {"sourceSystem": "TEST"}
            }
        }

        # Intercept fetch calls and return mock response
        def mock_fetch(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(test_response)
            )

        page.route("**/intake/test", mock_fetch)
        page.goto(FRONTEND_URL)

        # Start the feed
        start_btn = page.locator("#start-btn")
        start_btn.click()

        # Wait for dashboard to update
        page.wait_for_timeout(1000)

        # Check that dashboard fields were updated
        expect(page.locator("#dash-assetName")).to_have_text("Test Energy Asset")
        expect(page.locator("#dash-ledgerCode")).to_have_text("AFC-12345")
        expect(page.locator("#dash-tokenId")).to_have_text("TEST123ABC")
        expect(page.locator("#dash-facilityId")).to_have_text("TEST-FACILITY-01")
        expect(page.locator("#dash-utilization")).to_have_text("75.5 %")
        expect(page.locator("#dash-apiStatus")).to_have_text("OK (200)")

        # Check field count
        expect(page.locator("#dashboard-fields")).to_have_text("11")

        # Check live indicator
        expect(page.locator("#live-indicator-text")).to_have_text("LIVE")

        print("✅ Dashboard data update test passed")

    def test_feed_start_pause_resume(self, page: Page):
        """Test feed start, pause, and resume functionality."""
        print("🧪 Testing feed start/pause/resume...")

        # Mock successful API responses
        def mock_fetch(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "assetName": "Test Asset",
                    "ledgerCode": "AFC-123",
                    "tokenId": "TEST123",
                    "facilityId": "TEST-01",
                    "utilization": 50.0,
                    "sensorType": "Test",
                    "lastReading": {"value": 100.0}
                })
            )

        page.route("**/intake/test", mock_fetch)
        page.goto(FRONTEND_URL)

        # Start feed
        start_btn = page.locator("#start-btn")
        pause_btn = page.locator("#pause-btn")

        start_btn.click()
        expect(start_btn).to_be_disabled()
        expect(pause_btn).to_be_enabled()
        expect(pause_btn).to_have_text("Pause")

        # Pause feed
        pause_btn.click()
        expect(pause_btn).to_have_text("Resume")
        expect(page.locator("#live-indicator-text")).to_have_text("PAUSED")

        # Resume feed
        pause_btn.click()
        expect(pause_btn).to_have_text("Pause")
        expect(page.locator("#live-indicator-text")).to_have_text("LIVE")

        print("✅ Feed start/pause/resume test passed")

    def test_feed_speed_change(self, page: Page):
        """Test changing feed speed."""
        print("🧪 Testing feed speed change...")

        page.goto(FRONTEND_URL)

        speed_select = page.locator("#speed-select")

        # Check initial value
        expect(speed_select).to_have_value("2000")

        # Change to 4x speed
        speed_select.select_option("500")
        expect(speed_select).to_have_value("500")

        # Change to 2x speed
        speed_select.select_option("1000")
        expect(speed_select).to_have_value("1000")

        print("✅ Feed speed change test passed")

    def test_api_error_handling(self, page: Page):
        """Test handling of API errors."""
        print("🧪 Testing API error handling...")

        # Mock API error response
        def mock_fetch_error(route):
            route.fulfill(
                status=401,
                content_type="application/json",
                body=json.dumps({"error": "Unauthorized"})
            )

        page.route("**/intake/test", mock_fetch_error)
        page.goto(FRONTEND_URL)

        # Start feed
        start_btn = page.locator("#start-btn")
        start_btn.click()

        # Wait for error to be handled
        page.wait_for_timeout(1000)

        # Check error indicators
        expect(page.locator("#dash-apiStatus")).to_have_text("Error")
        expect(page.locator("#live-indicator-text")).to_have_text("ERROR")

        # Check feed log contains error message
        feed_log = page.locator("#feed-log")
        expect(feed_log).to_contain_text("API Error")

        # Check that feed stopped
        expect(start_btn).to_be_enabled()
        expect(page.locator("#pause-btn")).to_be_disabled()

        print("✅ API error handling test passed")

    def test_network_error_handling(self, page: Page):
        """Test handling of network connectivity errors."""
        print("🧪 Testing network error handling...")

        # Mock network failure
        def mock_network_error(route):
            route.abort()

        page.route("**/intake/test", mock_network_error)
        page.goto(FRONTEND_URL)

        # Start feed
        start_btn = page.locator("#start-btn")
        start_btn.click()

        # Wait for error handling
        page.wait_for_timeout(1000)

        # Check error indicators
        expect(page.locator("#live-indicator-text")).to_have_text("ERROR")

        # Check feed log contains network error
        feed_log = page.locator("#feed-log")
        expect(feed_log).to_contain_text("Failed to fetch")

        print("✅ Network error handling test passed")

    def test_dashboard_reset_functionality(self, page: Page):
        """Test dashboard reset functionality."""
        print("🧪 Testing dashboard reset...")

        # First populate dashboard with data
        def mock_fetch(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "assetName": "Reset Test Asset",
                    "ledgerCode": "AFC-RESET",
                    "msClass": "M2",
                    "masterTitleId": "TC-TRANS-12345",
                    "tokenId": "RESET123",
                    "siteName": "Reset Site",
                    "facilityId": "RESET-01",
                    "latitude": 40.0,
                    "longitude": -75.0,
                    "utilization": 42.0,
                    "sensorType": "Reset",
                    "lastReading": {"value": 252.0}
                })
            )

        page.route("**/intake/test", mock_fetch)
        page.goto(FRONTEND_URL)

        # Start feed to populate data
        start_btn = page.locator("#start-btn")
        start_btn.click()
        page.wait_for_timeout(1000)

        # Verify data is populated
        expect(page.locator("#dash-assetName")).to_have_text("Reset Test Asset")
        expect(page.locator("#dashboard-fields")).to_have_text("11")

        # Click reset
        reset_btn = page.locator("#reset-btn")
        reset_btn.click()
        
        # Wait a bit for reset to complete
        page.wait_for_timeout(500)

        # Verify dashboard is reset
        expect(page.locator("#dash-assetName")).to_have_text("-")
        expect(page.locator("#dashboard-fields")).to_have_text("0")

        # Check reset message in log (should be the initial message after reset)
        feed_log = page.locator("#feed-log")
        expect(feed_log).to_contain_text('Press "Start Feed" to begin the simulation')

        print("✅ Dashboard reset test passed")

    def test_feed_log_updates(self, page: Page):
        """Test that feed log properly updates with activities."""
        print("🧪 Testing feed log updates...")

        def mock_fetch(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "assetName": "Log Test Asset",
                    "facilityId": "LOG-01",
                    "utilization": 25.0,
                    "lastReading": {"value": 150.0}
                })
            )

        page.route("**/intake/test", mock_fetch)
        page.goto(FRONTEND_URL)

        # Start feed
        start_btn = page.locator("#start-btn")
        start_btn.click()

        # Wait for log updates
        page.wait_for_timeout(1000)

        feed_log = page.locator("#feed-log")

        # Check for success messages
        expect(feed_log).to_contain_text("Sending data for")
        expect(feed_log).to_contain_text("API Success")
        expect(feed_log).to_contain_text("Log Test Asset")

        print("✅ Feed log updates test passed")

    def test_ui_responsiveness(self, page: Page):
        """Test basic UI responsiveness and layout."""
        print("🧪 Testing UI responsiveness...")

        page.goto(FRONTEND_URL)

        # Check main layout elements exist
        expect(page.locator(".grid.grid-cols-1")).to_be_visible()
        expect(page.locator(".panel")).to_have_count(2)  # Left and right panels

        # Check button styling
        start_btn = page.locator("#start-btn")
        expect(start_btn).to_have_class("btn btn-green")

        # Check dashboard layout
        dashboard_items = page.locator(".dashboard-item")
        expect(dashboard_items).to_have_count(12)  # 12 dashboard fields

        print("✅ UI responsiveness test passed")

if __name__ == "__main__":
    print("🎭 Running CredainRWA Frontend Tests with Playwright...")
    print("=" * 60)
    print("Note: These tests require Playwright to be installed.")
    print("Install with: pip install pytest-playwright && playwright install")
    print("Run with: python -m pytest tests/test_frontend.py -v --browser chromium")
    print("=" * 60)