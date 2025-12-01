#!/usr/bin/env python3
"""
CredainRWA Frontend Tests using Playwright
Comprehensive test suite for the CredainRWA dashboard with 4-tab interface.

This test suite covers:
- Dashboard loading and initial state
- Tab navigation (Simulator, Upload, Registry, Assets)
- Live feed simulation controls
- File upload functionality
- Company and device registry
- Asset viewing with company filter
- Error handling scenarios

Prerequisites:
- pip install pytest-playwright
- playwright install chromium

Run with: python -m pytest tests/test_frontend.py -v --browser chromium
"""

import pytest
import json
from pathlib import Path
from playwright.sync_api import Page, expect

# Test configuration
BASE_URL = "http://127.0.0.1:8000"
FRONTEND_FILE = Path(__file__).parent.parent / "index.html"
FRONTEND_URL = f"file://{FRONTEND_FILE}"


class TestCredainRWAFrontend:
    """Test suite for CredainRWA frontend functionality."""

    def test_dashboard_initial_load(self, page: Page):
        """Test that dashboard loads with correct initial state."""
        page.goto(FRONTEND_URL)

        # Check page title
        expect(page).to_have_title("CredainRWA")

        # Check header
        header = page.locator("h1").first
        expect(header).to_contain_text("CredainRWA")

        # Check API status indicator exists
        api_status = page.locator("#api-status-text")
        expect(api_status).to_be_visible()

        # Check feed indicator
        feed_indicator = page.locator("#live-indicator-text")
        expect(feed_indicator).to_have_text("IDLE")

    def test_tab_navigation(self, page: Page):
        """Test tab navigation between all 4 tabs."""
        page.goto(FRONTEND_URL)

        # Check initial tab (Simulator)
        simulator_tab = page.locator("#tab-simulator")
        expect(simulator_tab).to_have_class(/border-green-500/)

        # Click Upload tab
        page.locator("#tab-upload").click()
        expect(page.locator("#content-upload")).to_be_visible()
        expect(page.locator("#content-simulator")).to_be_hidden()

        # Click Registry tab
        page.locator("#tab-registry").click()
        expect(page.locator("#content-registry")).to_be_visible()
        expect(page.locator("#content-upload")).to_be_hidden()

        # Click Assets tab
        page.locator("#tab-assets").click()
        expect(page.locator("#content-assets")).to_be_visible()
        expect(page.locator("#content-registry")).to_be_hidden()

        # Click back to Simulator
        page.locator("#tab-simulator").click()
        expect(page.locator("#content-simulator")).to_be_visible()

    def test_feed_controls_initial_state(self, page: Page):
        """Test that feed controls are in correct initial state."""
        page.goto(FRONTEND_URL)

        # Check buttons
        start_btn = page.locator("#start-btn")
        pause_btn = page.locator("#pause-btn")
        reset_btn = page.locator("#reset-btn")

        expect(start_btn).to_be_enabled()
        expect(pause_btn).to_be_disabled()
        expect(reset_btn).to_be_disabled()

        # Check speed slider
        speed_slider = page.locator("#speed-slider")
        expect(speed_slider).to_have_value("2000")

        # Check feed log
        feed_log = page.locator("#feed-log")
        expect(feed_log).to_contain_text("Start")

    def test_dashboard_fields_initial_state(self, page: Page):
        """Test dashboard fields start with placeholder values."""
        page.goto(FRONTEND_URL)

        # Check field count
        field_count = page.locator("#dashboard-fields")
        expect(field_count).to_have_text("0")

        # Check dashboard fields show "-"
        dashboard_fields = [
            "dash-assetName", "dash-ledgerCode", "dash-msClass", "dash-tokenId",
            "dash-siteName", "dash-facilityId", "dash-utilization"
        ]

        for field_id in dashboard_fields:
            field = page.locator(f"#{field_id}")
            expect(field).to_have_text("-")

    def test_upload_tab_elements(self, page: Page):
        """Test Upload tab has correct elements."""
        page.goto(FRONTEND_URL)
        page.locator("#tab-upload").click()

        # Check company registration section
        company_drop_zone = page.locator("#company-drop-zone")
        expect(company_drop_zone).to_be_visible()

        # Check sensor data upload section
        sensor_drop_zone = page.locator("#drop-zone")
        expect(sensor_drop_zone).to_be_visible()

        # Check sample format is shown
        sample_format = page.locator("text=Sample JSON Format")
        expect(sample_format).to_be_visible()

    def test_registry_tab_elements(self, page: Page):
        """Test Registry tab has correct elements."""
        page.goto(FRONTEND_URL)
        page.locator("#tab-registry").click()

        # Check companies container
        companies_container = page.locator("#companies-container")
        expect(companies_container).to_be_visible()

        # Check devices container
        devices_container = page.locator("#devices-container")
        expect(devices_container).to_be_visible()

        # Check refresh buttons
        expect(page.locator("#refresh-companies-btn")).to_be_visible()
        expect(page.locator("#refresh-devices-btn")).to_be_visible()

    def test_assets_tab_elements(self, page: Page):
        """Test Assets tab has correct elements."""
        page.goto(FRONTEND_URL)
        page.locator("#tab-assets").click()

        # Check company filter dropdown
        company_filter = page.locator("#assets-company-filter")
        expect(company_filter).to_be_visible()

        # Check assets container
        assets_container = page.locator("#assets-container")
        expect(assets_container).to_be_visible()

        # Check refresh button
        expect(page.locator("#refresh-assets-btn")).to_be_visible()

    def test_feed_controls_visibility_by_tab(self, page: Page):
        """Test feed controls only visible on Simulator tab."""
        page.goto(FRONTEND_URL)

        feed_controls = page.locator("#feed-controls")
        
        # Visible on Simulator tab
        expect(feed_controls).to_be_visible()

        # Hidden on Upload tab
        page.locator("#tab-upload").click()
        expect(feed_controls).to_be_hidden()

        # Hidden on Registry tab
        page.locator("#tab-registry").click()
        expect(feed_controls).to_be_hidden()

        # Hidden on Assets tab
        page.locator("#tab-assets").click()
        expect(feed_controls).to_be_hidden()

        # Visible again on Simulator
        page.locator("#tab-simulator").click()
        expect(feed_controls).to_be_visible()

    def test_dashboard_data_update_with_mock(self, page: Page):
        """Test dashboard updates when data is received (mocked API)."""
        test_response = {
            "assetName": "Test Energy Asset",
            "ledgerCode": "AFC-12345",
            "msClass": "M2",
            "masterTitleId": "TC-TRANS-67890",
            "tokenId": "TEST123ABC",
            "siteName": "Test Facility Site",
            "facilityId": "TEST-FACILITY-01",
            "company_id": "COMP-TEST-001",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "utilization": 75.5,
            "sensorType": "Power",
            "lastReading": {
                "partner": "Test Partner",
                "CredainRWAId": "TEST-001",
                "company_id": "COMP-TEST-001",
                "facilityId": "TEST-FACILITY-01",
                "assetId": "TEST-ASSET-01",
                "sensorId": "TEST-SENSOR-01",
                "measurementType": "power_output_kw",
                "unit": "kW",
                "value": 453.0,
                "periodStart": "2025-12-01T00:00:00Z",
                "periodEnd": "2025-12-01T01:00:00Z"
            }
        }

        # Intercept API calls
        def mock_fetch(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps(test_response)
            )

        page.route("**/intake/test", mock_fetch)
        page.goto(FRONTEND_URL)

        # Start the feed
        page.locator("#start-btn").click()

        # Wait for dashboard to update
        page.wait_for_timeout(1500)

        # Check dashboard fields were updated
        expect(page.locator("#dash-assetName")).to_have_text("Test Energy Asset")
        expect(page.locator("#dash-tokenId")).to_have_text("TEST123ABC")
        expect(page.locator("#dash-facilityId")).to_have_text("TEST-FACILITY-01")

    def test_feed_start_pause_resume(self, page: Page):
        """Test feed start, pause, and resume functionality."""
        # Mock API
        def mock_fetch(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "assetName": "Test Asset",
                    "ledgerCode": "AFC-123",
                    "tokenId": "TEST123",
                    "facilityId": "TEST-01",
                    "company_id": "COMP-TEST-001",
                    "utilization": 50.0,
                    "sensorType": "Test",
                    "lastReading": {"value": 100.0}
                })
            )

        page.route("**/intake/test", mock_fetch)
        page.goto(FRONTEND_URL)

        start_btn = page.locator("#start-btn")
        pause_btn = page.locator("#pause-btn")

        # Start feed
        start_btn.click()
        expect(start_btn).to_be_disabled()
        expect(pause_btn).to_be_enabled()
        expect(pause_btn).to_contain_text("Pause")

        # Pause feed
        page.wait_for_timeout(500)
        pause_btn.click()
        expect(pause_btn).to_contain_text("Resume")
        expect(page.locator("#live-indicator-text")).to_have_text("PAUSED")

        # Resume feed
        pause_btn.click()
        expect(pause_btn).to_contain_text("Pause")

    def test_reset_button(self, page: Page):
        """Test reset button clears dashboard."""
        # Mock API
        def mock_fetch(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({
                    "assetName": "Reset Test Asset",
                    "ledgerCode": "AFC-RESET",
                    "tokenId": "RESET123",
                    "facilityId": "RESET-01",
                    "company_id": "COMP-RESET-001",
                    "utilization": 42.0,
                    "sensorType": "Reset",
                    "lastReading": {"value": 252.0}
                })
            )

        page.route("**/intake/test", mock_fetch)
        page.goto(FRONTEND_URL)

        # Start feed to populate data
        page.locator("#start-btn").click()
        page.wait_for_timeout(1000)

        # Verify data is populated
        expect(page.locator("#dash-assetName")).not_to_have_text("-")

        # Click reset
        page.locator("#reset-btn").click()
        page.wait_for_timeout(500)

        # Verify dashboard is reset
        expect(page.locator("#dash-assetName")).to_have_text("-")
        expect(page.locator("#dashboard-fields")).to_have_text("0")

    def test_api_error_handling(self, page: Page):
        """Test handling of API errors."""
        # Mock API error
        def mock_fetch_error(route):
            route.fulfill(
                status=401,
                content_type="application/json",
                body=json.dumps({"error": "Unauthorized"})
            )

        page.route("**/intake/test", mock_fetch_error)
        page.goto(FRONTEND_URL)

        # Start feed
        page.locator("#start-btn").click()
        page.wait_for_timeout(1000)

        # Check error indicators
        expect(page.locator("#live-indicator-text")).to_have_text("ERROR")

        # Check feed log contains error
        expect(page.locator("#feed-log")).to_contain_text("Error")


if __name__ == "__main__":
    print("🎭 Running CredainRWA Frontend Tests with Playwright...")
    print("=" * 60)
    print("Install with: pip install pytest-playwright && playwright install chromium")
    print("Run with: python -m pytest tests/test_frontend.py -v --browser chromium")
    print("=" * 60)