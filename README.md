# CredainRWA - Energy Asset Data Intake Platform

A "Stage 1.5" prototype that simulates the full tokenization and ledgering process for Real World Assets (RWA) in the energy sector. This system bridges "Stage One" (raw data logging) and "Stage Two" (live dashboard) by delivering a high-fidelity demo with flat-file storage.

---

## What This Solution Does

### The Big Picture

This platform enables **energy companies** to:

1. **Register** companies and their IoT devices in the platform
2. **Submit** raw sensor data from equipment (generators, flow meters, etc.)
3. **Tokenize** assets with mock "official" identifiers (Token IDs, Ledger Codes, etc.)
4. **Track** everything in company-specific ledgers
5. **View** dashboards showing tokenized assets by company

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER'S BROWSER                                 │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        index.html (Dashboard)                         │  │
│  │                                                                       │  │
│  │  [Live Simulator] [Upload Data] [Registry] [Tokenized Assets]         │  │
│  │                                                                       │  │
│  │  • Live feed simulation with real-time API calls                      │  │
│  │  • JSON file upload for bulk registration                             │  │
│  │  • View registered companies and devices                              │  │
│  │  • Browse tokenized assets filtered by company                        │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         FASTAPI SERVER (main.py)                            │
│                                                                             │
│  Endpoints:                                                                 │
│  ├── POST /register/bulk     → Bulk register companies & devices           │
│  ├── POST /intake/test       → Single sensor reading (live feed)           │
│  ├── POST /intake/bulk       → Bulk sensor data upload                     │
│  ├── GET  /companies         → List all registered companies               │
│  ├── GET  /companies/{id}    → Company details                             │
│  ├── GET  /companies/{id}/assets  → Company's tokenized assets             │
│  ├── GET  /companies/{id}/devices → Company's registered devices           │
│  ├── GET  /companies/{id}/ledger  → Company's ledger entries               │
│  ├── GET  /devices           → All registered devices                      │
│  └── GET  /assets            → All tokenized assets                        │
│                                                                             │
│  Mock 818Agent: Enriches sensor data with Token IDs, Ledger Codes, GPS     │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
              ┌───────────────────────────────────────┐
              │           data/ folder                │
              │  ├── db.json (companies, devices,     │
              │  │           assets)                  │
              │  └── ledgers/                         │
              │      ├── COMP-XXX.csv                 │
              │      └── COMP-YYY.csv                 │
              └───────────────────────────────────────┘
```

---

## Quick Start

### 1. Setup Environment

```bash
chmod +x credainnet.sh
./credainnet.sh setup
```

This creates a `kosha` conda environment and installs dependencies.

### 2. Start the Server

```bash
./credainnet.sh start
```

Or use the interactive menu:
```bash
./credainnet.sh
```

### 3. Open the Dashboard

Open `index.html` in your browser, or run:
```bash
./credainnet.sh run
```

---

## Usage Guide

### Tab 1: Live Simulator

Simulates real-time sensor data submission:
- Click **Start** to begin sending mock sensor readings
- Adjust **Speed** slider for faster/slower feed
- Watch the **Asset Dashboard** populate with enriched data

### Tab 2: Upload Data

**Register Companies & Devices:**
Upload a JSON file with this format:
```json
{
  "companies": [
    {"name": "Kisosen Energy", "description": "Oil field energy provider"}
  ],
  "devices": [
    {
      "company_name": "Kisosen Energy",
      "device_id": "GENSET-POWER-01",
      "device_type": "Generator",
      "facility_id": "OILFIELD-DELTA-01"
    }
  ]
}
```

**Upload Sensor Data:**
Upload sensor readings to tokenize assets:
```json
[
  {
    "partner": "Kisosen Energy",
    "CredainRWAId": "KISOSEN-001",
    "company_id": "COMP-KISOSEN-ENERGY-123",
    "facilityId": "OILFIELD-DELTA-01",
    "assetId": "MICROGRID-GENSET-01",
    "sensorId": "GENSET-POWER-01",
    "measurementType": "power_output_kw",
    "unit": "kW",
    "value": 482.3,
    "periodStart": "2025-11-06T00:00:00Z",
    "periodEnd": "2025-11-06T01:00:00Z"
  }
]
```

### Tab 3: Registry

View all registered:
- **Companies** - Click a company to filter devices
- **Devices** - Shows device ID, type, facility, and status

### Tab 4: Tokenized Assets

Browse all tokenized assets with:
- Company filter dropdown
- Token ID, Ledger Code, utilization metrics
- Asset details and sensor type

---

## API Reference

### Authentication

All `/intake/*` endpoints require:
```
Authorization: Bearer TEST_CREDAINRWA_KEY_123
```

### Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/` | GET | No | API status |
| `/register/bulk` | POST | No | Register companies and devices |
| `/companies` | GET | No | List all companies |
| `/companies/{id}` | GET | No | Get company details |
| `/companies/{id}/assets` | GET | No | Get company's assets |
| `/companies/{id}/devices` | GET | No | Get company's devices |
| `/companies/{id}/ledger` | GET | No | Get company's ledger |
| `/devices` | GET | No | List all devices |
| `/assets` | GET | No | List all assets |
| `/assets/{facility_id}` | GET | No | Get single asset |
| `/intake/test` | POST | Yes | Submit single sensor reading |
| `/intake/bulk` | POST | Yes | Submit multiple readings |

---

## CLI Commands

```bash
./credainnet.sh setup    # Create conda env, install packages
./credainnet.sh start    # Start the FastAPI server
./credainnet.sh stop     # Stop the server
./credainnet.sh status   # Check if server is running
./credainnet.sh logs     # View live logs
./credainnet.sh reset    # Clear all data and restart
./credainnet.sh test     # Run test suite
./credainnet.sh run      # Start server and open dashboard
```

Or run `./credainnet.sh` without arguments for an interactive menu.

---

## Data Files

| File | Description |
|------|-------------|
| `data/db.json` | Main database (companies, devices, assets) |
| `data/ledgers/*.csv` | Per-company ledger files |
| `data/sample-registration.json` | Example company/device registration |
| `data/sample-sensor-data.json` | Example sensor data for tokenization |

---

## Mock "Stage Two" Fields Generated

| Field | Example | Description |
|-------|---------|-------------|
| `tokenId` | `A7F3B2C1` | Unique asset token |
| `ledgerCode` | `AFC-742` | Financial ledger reference |
| `msClass` | `M2` | Asset classification |
| `masterTitleId` | `TC-TRANS-8821` | Master title document |
| `siteName` | `Oilfield Site` | Human-readable location |
| `latitude/longitude` | `32.4521/-98.7234` | GPS coordinates |
| `utilization` | `80.4%` | Asset utilization |
| `company_id` | `COMP-KISOSEN-123` | Associated company |

---

## Project Structure

```
kosha/
├── main.py              # FastAPI backend server
├── index.html           # Web dashboard (4 tabs)
├── credainnet.sh        # CLI control script
├── requirements.txt     # Python dependencies
├── data/
│   ├── db.json          # Database
│   ├── ledgers/         # Per-company CSV ledgers
│   ├── sample-registration.json
│   └── sample-sensor-data.json
├── tests/
│   ├── run_tests.py     # Test runner
│   ├── test_api.py      # Backend API tests
│   └── test_frontend.py # Playwright UI tests
├── logs/
│   └── credainrwa_api.log
└── docs/
    └── architecture.md  # Technical architecture
```

---

## Running Tests

```bash
# Run all tests
./credainnet.sh test

# Run only backend tests
./credainnet.sh test --backend

# Run only frontend tests
./credainnet.sh test --frontend
```

---

## Stage Comparison

| Stage | Description |
|-------|-------------|
| **Stage One** | Basic API that accepts raw sensor data |
| **Stage Two** | Full tokenization with blockchain, rich UI |
| **Stage 1.5** (this) | Accepts Stage One data, mocks Stage Two outputs |

This lets you experience the full user workflow without needing the real tokenization backend.