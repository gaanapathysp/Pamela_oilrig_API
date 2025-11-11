# CredainRWA Stage 1.5 Prototype - How It Works

## High-Level Architecture Overview

This "Stage 1.5" prototype bridges the gap between our "Stage One" (raw data logging) and the "Stage Two" (live dashboard demo).

It delivers the full UI experience from the CredainRWA video (live feed, 12-field dashboard) but uses a mocked "flat-file" backend with no database. It's a "responsible rebel" move to create a high-fidelity demo.

## Core Logic

- Frontend (index.html) simulates a live feed, sending one sensor record at a time to the backend.
- Backend (main.py) receives the raw data.
- It runs a "Mock 818Agent" function to generate the missing "Stage Two" fields (like Token ID, Ledger Code, etc.).
- It "persists" this data by saving to db.json (a mock database) and ledger.csv (a mock ledger).
- The backend returns the full, enriched "Stage Two" data (all 12+ fields) to the frontend.
- Frontend receives the enriched data and populates the full CredainRWA video dashboard.

## Key Technologies

- **Backend**: Python 3.9 + FastAPI (with Uvicorn for serving), Pydantic for data validation.
- **Frontend**: HTML/JS (with Tailwind CSS for styling).
- **Environment**: Conda for backend isolation.
- **Communication**: HTTP POST requests (JSON) over localhost.

## Text-Based Architecture Diagram

```
 [ index.html ]                           [ main.py (FastAPI on :8000) ]
 (Live Feed UI)                           (Mock 818Agent)
      |                                        |
      | 1. POST /intake/test                   |
      |    (Raw SensorData)                    |
      |--------------------------------------->| 2. run_mock_818_agent()
      |                                        |    |
      |                                        |    +--> [ db.json ] (Write)
      |                                        |    |
      |                                        |    +--> [ ledger.csv ] (Write)
      |                                        |
      | 4. (Full AssetData Response)           | 3. return enriched_data
      |<---------------------------------------|
      |
 5. (Update Full Dashboard)
```

credainnet.sh (Control Script) manages the main.py process.

## Step-by-Step How It Works

1. **Setup & Start**:
   - Run `./credainnet.sh setup` → Creates the kosha Conda env and installs all Python dependencies.
   - Run `./credainnet.sh start` → Launches the FastAPI server inside the Conda env on `http://127.0.0.1:8000`.

2. **Frontend Interaction**:
   - Open `index.html` in a web browser.
   - The page shows the "Client API Data Stream" (left) and the full 12-field "CredainRWA Asset Dashboard" (right).

3. **"Live Feed" Simulation**:
   - Click "Start Feed".
   - JavaScript starts an interval (e.g., every 2 seconds).
   - On each interval, it takes one record from sampleData (e.g., Kisosen Energy), slightly randomizes its value, and sends it to the API.

4. **Backend "Stage 1.5" Processing**:
   - main.py receives the single SensorData object at `/intake/test`.
   - It runs `run_mock_818_agent(data, ...)`:
     - "Registration": It checks db.json to see if it's "registered" this asset (using facilityId as a key).
     - If New: It generates a mock Token ID, Ledger Code, MS Class, Latitude, etc.
     - If Known: It loads the old data and just updates the utilization and lastReading.
   - "Persistence":
     - It saves the new/updated asset data to db.json.
     - It appends a new line to ledger.csv with the timestamp, ledger code, and value.
   - Response: The API returns the full, enriched AssetData object (all 12+ fields) as a JSON response.

5. **Frontend Response Handling**:
   - The JavaScript receives the full AssetData JSON from the API.
   - It calls `updateDashboard()`, which populates all 12 fields on the dashboard (dash-assetName, dash-tokenId, etc.).
   - The user sees the dashboard light up with the fully processed, "Stage Two" data.

6. **Monitoring & Control**:
   - `./credainnet.sh logs`: Shows the "Stage One" raw data intake log.
   - `db.json`: You can open this file to see the "registered" assets.
   - `ledger.csv`: You can open this file to see the mock "ledger" entries.
   - `./credainnet.sh stop`: Stops the server.

## Key Points

- **High-Fidelity Demo**: This looks and feels like the "Stage Two" video.
- **No "Real" Backend**: It's all a "rebel" mock. We have no "real" database, no event queue, and no separate "818Agent."
- **Flat-File DB**: db.json and ledger.csv act as our simple, tangible "database" and "ledger."
- **Best of Both Worlds**: We deliver the "Stage Two" experience using "Stage One" technology.



Text-Based Architecture Diagram

```text
```
+-------------------+       +-------------------+       +-------------------+
|   User (Browser)  |       |   Frontend        |       |   Backend API     |
|   - Opens         |       |   (index.html)    |       |   (main.py)       |
|     index.html    |       |   - Simulates     |       |   - Validates      |
|                   |       |     sensor feed   |       |     API key       |
+-------------------+       |   - Sends POST    |       |   - Validates      |
          |                 |     requests      |       |     JSON          |
          |                 +-------------------+       |   - Logs data      |
          |                           |                 |   - Responds       |
          |                           |                 +-------------------+
          |                           | POST /intake/test
          |                           | (JSON: sensor data)
          |                           |
          +---------------------------+-------------------------+
                                      |
                                      v
                         +-------------------+
                         |   Control Script  |
                         |   (credainnet.sh) |
                         |   - Starts/Stops  |
                         |     backend       |
                         |   - Manages logs  |
                         +-------------------+
```
```

- Arrows show data flow.
- The frontend simulates sensor data and calls the API.
- Backend logs to console/files (no DB).

Step-by-Step How It Works

1. Setup & Start:
   - Run `./credainnet.sh setup` → Creates requirements.txt and installs FastAPI, Uvicorn, Pydantic.
   - Run `./credainnet.sh start` → Launches the FastAPI server on `http://127.0.0.1:8000` (background process).
   - Server logs to logs/credainrwa_api.log and saves PID.

2. Frontend Interaction:
   - Open index.html in a browser.
   - The page shows a "Client API Data Stream" panel (left) and "CredainRWA Dashboard" (right).
   - Click "Start Feed" → Simulates sending sensor data every few seconds.

3. Data Simulation & API Call:
   - Frontend generates sample data (e.g., partner: "Kisosen Energy", measurementType: "power_output_kw", value: 482.3).
   - Sends POST to `http://127.0.0.1:8000/intake/test`.
   - Headers: Authorization: Bearer TEST_CREDAINRWA_KEY_123.
   - Body: JSON matching the PDF schema.

4. Backend Processing:
   - Receives POST at /intake/test.
   - Auth: Checks Bearer TEST_CREDAINRWA_KEY_123.
   - Validation: Parses JSON against SensorData model (required fields: partner, companyId, facilityId, assetId, sensorId, measurementType, unit, value, periodStart, periodEnd).
   - Errors: 401 for bad auth, 400 for missing fields or invalid JSON, 405 for non-POST.
   - Success: Logs in PDF format (e.g., [CredainRWA Intake Test] partner=Kisosen Energy...), returns 200 with {"status": "ok", "received": true, ...}.

5. Frontend Response Handling:
   - On success: Updates dashboard (e.g., shows last sensor reading).
   - On error: Logs error and updates status.

6. Monitoring & Control:
   - Run `./credainnet.sh logs` → View live logs.
   - Run `./credainnet.sh status` → Check server.
   - Run `./credainnet.sh stop` → Stop server.

Key Points

- No Database: Data is logged only (Stage One stub).
- Local Only: Runs on localhost.
- Spec-Driven: Matches PDF exactly (endpoint, auth, schema, logging).
- Simulation: Frontend mimics partner submissions for testing.

- **File Upload**: Tests batch intake via JSON files.

## Code Organization & Recent Updates

### ✅ Code Restructuring Complete

I've successfully restructured the codebase to organize data files in a dedicated `data/` folder. Here's what was accomplished:

#### 📁 Directory Structure Changes

**Before:**
```
kosha/
├── db.json
├── ledger.csv
├── sample-intake.json
└── [other files...]
```

**After:**
```
kosha/
├── data/
│   ├── db.json
│   ├── ledger.csv
│   └── sample-intake.json
├── logs/
│   └── credainrwa_api.log
└── [other files...]
```

#### 🔧 Code Updates

**main.py**: Updated file path constants

```python
**main.py**: Updated file path constants

```python
DB_FILE = "data/db.json"
LEDGER_FILE = "data/ledger.csv"
```

**credainnet.sh**:

- Added `data/` directory creation in `setup()` function
- Added `logs/` directory creation in `setup()` function
- Updated `reset()` function to use new paths
- Updated `LOG_FILE` path to `logs/m5_api.log`

#### ✅ Verification Results

- **API Functionality**: ✅ Tested and working - returns enriched AssetData
- **File Persistence**: ✅ Files created and updated in `data/` directory
- **Reset Functionality**: ✅ Properly clears files in new location
- **Server Management**: ✅ Starts/stops/restarts with restructured code

#### 🎯 Benefits

- **Better Organization**: Data files are now logically grouped
- **Cleaner Root Directory**: Less clutter in the main project folder
- **Scalability**: Easy to add more data files to the `data/` folder
- **Git Management**: Data files can be easily ignored or managed separately

The system maintains full Stage 1.5 functionality with the improved file organization. All paths have been updated consistently across the codebase.

