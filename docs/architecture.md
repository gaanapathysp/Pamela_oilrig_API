# CredainRWA Stage 1.5 - Technical Architecture

## Overview

This "Stage 1.5" prototype bridges the gap between "Stage One" (raw data logging) and "Stage Two" (live dashboard demo). It delivers the full UI experience with a mocked flat-file backend.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER'S BROWSER                                 │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                      index.html (4-Tab Dashboard)                     │  │
│  │                                                                       │  │
│  │  Tab 1: Live Simulator    Tab 2: Upload Data                         │  │
│  │  ├── Feed controls        ├── Company/Device registration            │  │
│  │  ├── Speed slider         └── Sensor data upload                     │  │
│  │  └── Asset dashboard                                                  │  │
│  │                                                                       │  │
│  │  Tab 3: Registry          Tab 4: Tokenized Assets                    │  │
│  │  ├── Companies list       ├── Company filter                         │  │
│  │  └── Devices list         └── Asset cards                            │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                    HTTP Requests (POST/GET)
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                       FASTAPI SERVER (main.py:8000)                         │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         API ENDPOINTS                                │   │
│  │                                                                      │   │
│  │  Registration:                                                       │   │
│  │  ├── POST /register/bulk      → Bulk companies & devices             │   │
│  │  └── POST /companies          → Single company                       │   │
│  │                                                                      │   │
│  │  Data Intake (requires API key):                                     │   │
│  │  ├── POST /intake/test        → Single sensor reading                │   │
│  │  └── POST /intake/bulk        → Batch sensor readings                │   │
│  │                                                                      │   │
│  │  Query (no auth):                                                    │   │
│  │  ├── GET /companies           → List companies                       │   │
│  │  ├── GET /companies/{id}      → Company details                      │   │
│  │  ├── GET /companies/{id}/assets  → Company assets                    │   │
│  │  ├── GET /companies/{id}/devices → Company devices                   │   │
│  │  ├── GET /companies/{id}/ledger  → Company ledger                    │   │
│  │  ├── GET /devices             → All devices                          │   │
│  │  ├── GET /assets              → All assets                           │   │
│  │  └── GET /assets/{facility_id}   → Single asset                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      MOCK 818AGENT                                   │   │
│  │                                                                      │   │
│  │  run_mock_818_agent(sensor_data, db_data):                          │   │
│  │  1. Check if asset exists for company                                │   │
│  │  2. Generate/update mock fields:                                     │   │
│  │     - tokenId (UUID)           - ledgerCode (AFC-XXX)               │   │
│  │     - msClass (M1/M2/M3)       - masterTitleId (TC-TRANS-XXXX)      │   │
│  │     - siteName                 - latitude/longitude                  │   │
│  │     - utilization (value/600*100)                                   │   │
│  │  3. Store in company-scoped db structure                            │   │
│  │  4. Append to company-specific ledger CSV                           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
              ┌───────────────────────────────────────┐
              │           data/ folder                │
              │                                       │
              │  db.json                              │
              │  {                                    │
              │    "companies": {                     │
              │      "COMP-XXX": {                    │
              │        "info": {...},                 │
              │        "assets": {...},               │
              │        "devices": {...}               │
              │      }                                │
              │    }                                  │
              │  }                                    │
              │                                       │
              │  ledgers/                             │
              │  ├── COMP-XXX.csv                     │
              │  └── COMP-YYY.csv                     │
              └───────────────────────────────────────┘
```

---

## Key Technologies

| Component | Technology | Purpose |
|-----------|------------|---------|
| Backend | Python 3.9 + FastAPI | REST API server |
| Server | Uvicorn | ASGI server |
| Validation | Pydantic | Data models |
| Frontend | HTML/JS + Tailwind CSS | Dashboard UI |
| Environment | Conda (kosha) | Python isolation |
| Storage | JSON + CSV flat files | Mock database |

---

## Data Models

### SensorData (Input)
```python
class SensorData(BaseModel):
    partner: str              # e.g. "Kisosen Energy"
    companyId: str            # CredainRWA ID (alias: CredainRWAId)
    company_id: str           # Company reference for storage
    facilityId: str           # Facility identifier
    assetId: str              # Asset identifier
    sensorId: str             # Sensor identifier
    measurementType: str      # e.g. "power_output_kw"
    unit: str                 # e.g. "kW"
    value: float              # Sensor reading
    periodStart: str          # ISO timestamp
    periodEnd: str            # ISO timestamp
    metadata: Optional[dict]  # Additional data
```

### AssetData (Output - Enriched)
```python
class AssetData(BaseModel):
    assetName: str            # Generated: "{partner} Asset"
    ledgerCode: str           # Generated: "AFC-XXX"
    msClass: str              # Generated: "M1/M2/M3"
    masterTitleId: str        # Generated: "TC-TRANS-XXXX"
    tokenId: str              # Generated: UUID prefix
    siteName: str             # Generated from facilityId
    facilityId: str           # From input
    company_id: str           # From input
    latitude: float           # Generated: 25.0-45.0
    longitude: float          # Generated: -110.0 to -80.0
    utilization: float        # Calculated: value/600*100
    sensorType: str           # Extracted from measurementType
    lastReading: SensorData   # Original sensor data
```

---

## API Authentication

```
Authorization: Bearer TEST_CREDAINRWA_KEY_123
```

Required for `/intake/*` endpoints only. Query endpoints are open.

---

## Database Schema (db.json)

```json
{
  "companies": {
    "COMP-KISOSEN-ENERGY-123": {
      "info": {
        "id": "COMP-KISOSEN-ENERGY-123",
        "name": "Kisosen Energy",
        "description": "Oil field energy provider",
        "created_at": "2025-12-01T10:00:00Z",
        "status": "active"
      },
      "assets": {
        "OILFIELD-DELTA-01": {
          "assetName": "Kisosen Energy Asset",
          "tokenId": "A7F3B2C1",
          "ledgerCode": "AFC-742",
          "company_id": "COMP-KISOSEN-ENERGY-123",
          "utilization": 80.4,
          "lastReading": {...}
        }
      },
      "devices": {
        "GENSET-POWER-01": {
          "device_id": "GENSET-POWER-01",
          "company_id": "COMP-KISOSEN-ENERGY-123",
          "device_type": "Generator",
          "facility_id": "OILFIELD-DELTA-01",
          "status": "active"
        }
      }
    }
  }
}
```

---

## Ledger Format (CSV)

Each company has its own ledger file: `data/ledgers/{company_id}.csv`

```csv
Timestamp,LedgerCode,Asset,Value,Unit
2025-12-01T10:30:00Z,AFC-742,Kisosen Energy Asset,482.3,kW
2025-12-01T11:30:00Z,AFC-742,Kisosen Energy Asset,495.1,kW
```

---

## Data Flow

### Company & Device Registration
```
1. User uploads JSON → POST /register/bulk
2. Server generates company IDs (COMP-{NAME}-{RANDOM})
3. Companies stored in db.json with info, empty assets/devices
4. Devices linked to companies by name lookup
5. Response: count of registered companies and devices
```

### Sensor Data Processing
```
1. Sensor reading received → POST /intake/test
2. Auth validated (Bearer token)
3. Schema validated (Pydantic)
4. Mock 818Agent processes:
   - Checks if asset exists for company
   - New asset: Generate all mock fields
   - Existing asset: Update utilization
5. Persist to db.json (company-scoped)
6. Append to company ledger CSV
7. Return enriched AssetData
```

---

## CLI Commands (credainnet.sh)

| Command | Description |
|---------|-------------|
| `setup` | Create conda env, install deps |
| `start` | Launch FastAPI server |
| `stop` | Stop server process |
| `status` | Check server status |
| `logs` | Tail log file |
| `reset` | Clear data, restart server |
| `test` | Run pytest suite |
| `run` | Start + open dashboard |

---

## File Structure

```
kosha/
├── main.py              # FastAPI application
├── index.html           # 4-tab dashboard
├── credainnet.sh        # CLI control script
├── requirements.txt     # Python dependencies
├── data/
│   ├── db.json          # Main database
│   ├── ledgers/         # Per-company CSVs
│   ├── sample-registration.json
│   └── sample-sensor-data.json
├── tests/
│   ├── run_tests.py     # Unified test runner
│   ├── test_api.py      # Backend tests
│   └── test_frontend.py # Playwright tests
├── logs/
│   └── credainrwa_api.log
└── docs/
    └── architecture.md
```

---

## Stage Comparison

| Feature | Stage One | Stage 1.5 (This) | Stage Two |
|---------|-----------|------------------|-----------|
| API Input | Raw sensor | Raw sensor | Raw sensor |
| Output | Log only | Enriched mock data | Real tokens |
| Storage | None/log | JSON + CSV | Blockchain |
| UI | None | Full dashboard | Full dashboard |
| Token IDs | None | Mock UUIDs | Real chain IDs |
| Authentication | Basic | Bearer token | OAuth/JWT |

