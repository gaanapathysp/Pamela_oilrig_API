#!/usr/bin/env python3
"""
CredainRWA Test Runner
Unified test runner for both backend API and frontend Playwright tests.

Usage:
    python tests/run_tests.py                 # Run all tests
    python tests/run_tests.py --backend       # Run only backend tests
    python tests/run_tests.py --frontend      # Run only frontend tests
    python tests/run_tests.py --verbose       # Verbose output
"""

import subprocess
import sys
import os
import argparse
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import pytest
        print("✅ pytest is available")
    except ImportError:
        print("❌ pytest not found. Install with: pip install pytest")
        return False

    try:
        import fastapi
        print("✅ FastAPI is available")
    except ImportError:
        print("❌ FastAPI not found. Install with: pip install fastapi")
        return False

    try:
        from playwright.sync_api import sync_playwright
        print("✅ Playwright is available")
    except ImportError:
        print("❌ Playwright not found. Install with: pip install pytest-playwright")
        print("   Then run: playwright install")
        return False

    return True

def run_backend_tests(verbose=False):
    """Run backend API tests."""
    print("\n🚀 Running Backend API Tests...")
    print("=" * 40)

    cmd = [sys.executable, "-m", "pytest", "tests/test_api.py", "-v"]
    if verbose:
        cmd.append("--capture=no")

    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent.parent)
        return result.returncode == 0
    except FileNotFoundError:
        print("❌ pytest not found. Please install pytest.")
        return False

def run_frontend_tests(verbose=False):
    """Run frontend Playwright tests."""
    print("\n🎭 Running Frontend Playwright Tests...")
    print("=" * 40)

    # Check if server is running
    try:
        import requests
        response = requests.get("http://127.0.0.1:8000/", timeout=2)
        if response.status_code != 200:
            print("⚠️  Warning: Backend server may not be running on port 8000")
            print("   Frontend tests may fail. Start server with: ./credainnet.sh start")
    except:
        print("⚠️  Warning: Cannot connect to backend server on port 8000")
        print("   Frontend tests may fail. Start server with: ./credainnet.sh start")

    cmd = [sys.executable, "-m", "pytest", "tests/test_frontend.py", "-v", "--browser", "chromium"]
    if verbose:
        cmd.append("--capture=no")

    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent.parent)
        return result.returncode == 0
    except FileNotFoundError:
        print("❌ pytest not found. Please install pytest.")
        return False

def main():
    parser = argparse.ArgumentParser(description="CredainRWA Test Runner")
    parser.add_argument("--backend", action="store_true", help="Run only backend tests")
    parser.add_argument("--frontend", action="store_true", help="Run only frontend tests")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")

    args = parser.parse_args()

    print("🧪 CredainRWA Test Suite")
    print("=" * 50)

    # Check dependencies
    if not check_dependencies():
        print("\n❌ Missing dependencies. Please install required packages.")
        sys.exit(1)

    # Determine which tests to run
    run_backend = args.backend or not (args.backend or args.frontend)
    run_frontend = args.frontend or not (args.backend or args.frontend)

    results = []

    if run_backend:
        backend_success = run_backend_tests(args.verbose)
        results.append(("Backend API Tests", backend_success))

    if run_frontend:
        frontend_success = run_frontend_tests(args.verbose)
        results.append(("Frontend Playwright Tests", frontend_success))

    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print("=" * 50)

    all_passed = True
    for test_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{test_name}: {status}")
        if not success:
            all_passed = False

    print("=" * 50)
    if all_passed:
        print("🎉 All tests passed successfully!")
        sys.exit(0)
    else:
        print("❌ Some tests failed. Check output above for details.")
        sys.exit(1)

if __name__ == "__main__":
    main()