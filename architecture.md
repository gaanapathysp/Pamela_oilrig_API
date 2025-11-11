M5Bank Stage One Prototype - How It Works

## High-Level Architecture Overview

This is a simple client-server setup for a demo/prototype oilfield micro-grid sensor data intake system. It is designed to be a 1:1 implementation of the "M5Bank Enterprise Business (Kisosen Energy) Intake – Stage One" specification from the PDF.

It allows partners like Kisosen Energy to POST sensor readings (e.g., power output, gas flow) to a test API endpoint. The API validates the data, logs it, and returns a success/error response. This is a stub for testing, with no database or production features yet.

## Components

- **Control Script (credainnet.sh)**: A Bash script to manage the backend server (setup, start, stop, logs) using a Conda environment.
- **Backend (main.py)**: A FastAPI server that provides the `/intake/test` API endpoint. It handles authentication, data validation (against the M5 spec), and logging.
- **Frontend (index.html)**: A static HTML/JS page that allows uploading a JSON file of sensor data and sends it to the API, updating a dashboard.
- **Data (sample-intake.json)**: A sample JSON file containing sensor data formatted exactly like the PDF examples.

## Data Flow

1. User selects `sample-intake.json` in the frontend.
2. Frontend validates the JSON and sends HTTP POST to the backend.
3. Backend validates auth, JSON, and required fields; logs successful payloads; returns response.
4. Frontend updates the dashboard with results.

## Key Technologies

- **Backend**: Python 3.9 + FastAPI (with Uvicorn for serving), Pydantic for data validation.
- **Frontend**: HTML/JS (with Tailwind CSS for styling).
- **Environment**: Conda for backend isolation.
- **Communication**: HTTP POST requests (JSON) over localhost.

## Text-Based Architecture Diagram

```text
+-------------------+       +-------------------+       +-------------------+
|   User (Browser)  |       |   Frontend        |       |   Backend API     |
|   - Opens         |       |   (index.html)    |       |   (main.py)       |
|     index.html    |       |   - Uploads       |       |   - Validates      |
|                   |       |     JSON file     |       |     API key       |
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

- Arrows show data flow.
- The frontend uploads JSON files and calls the API.
- Backend logs to files (no DB).

## Step-by-Step How It Works

1. **Setup & Start**:
   - Run `./credainnet.sh setup` → Creates Conda env 'kosha', requirements.txt, installs packages.
   - Run `./credainnet.sh start` → Launches FastAPI server in Conda env on `http://127.0.0.1:8000`.
   - Server logs to `m5_api.log` and saves PID to `m5_api.pid`.

2. **Frontend Interaction**:
   - Open `index.html` in a browser.
   - The page shows a "Client API Data Stream" panel (left) and "M5Bank Dashboard" (right).

3. **Data Upload & API Call**:
   - Click "1. Upload Sensor Data JSON File" and select `sample-intake.json`.
   - Click "2. Validate & Send to API".
   - Frontend validates JSON, sends POST to `http://127.0.0.1:8000/intake/test`.
   - Headers: `Authorization: Bearer TEST_M5BANK_KEY_123`.
   - Body: JSON array of sensor data.

4. **Backend Processing**:
   - Receives POST at `/intake/test`.
   - Auth: Checks `Bearer TEST_M5BANK_KEY_123`.
   - Validation: Parses against `SensorData` model.
   - Errors: 401 for bad auth, 400 for missing fields/invalid JSON.
   - Success: Logs in format `[M5Bank Intake Test] partner=Kisosen Energy...`, returns `{"status": "ok", "received": true, ...}`.

5. **Frontend Response Handling**:
   - On success: Updates dashboard with last sensor data.
   - On error: Logs error and shows in dashboard.

6. **Monitoring & Control**:
   - Run `./credainnet.sh logs` → View live `m5_api.log`.
   - Run `./credainnet.sh status` → Check server.
   - Run `./credainnet.sh stop` → Stop server.

## Key Points

- **No Database**: Data logged only (Stage One stub).
- **Local Only**: Runs on localhost.
- **Spec-Driven**: Matches PDF exactly.
- **File Upload**: Tests batch intake via JSON files.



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
   - Server logs to kosha_api.log and saves PID.

2. Frontend Interaction:
   - Open index.html in a browser.
   - The page shows a "Client API Data Stream" panel (left) and "M5Bank Dashboard" (right).
   - Click "Start Feed" → Simulates sending sensor data every few seconds.

3. Data Simulation & API Call:
   - Frontend generates sample data (e.g., partner: "Kisosen Energy", measurementType: "power_output_kw", value: 482.3).
   - Sends POST to `http://127.0.0.1:8000/intake/test`.
   - Headers: Authorization: Bearer TEST_M5BANK_KEY_123.
   - Body: JSON matching the PDF schema.

4. Backend Processing:
   - Receives POST at /intake/test.
   - Auth: Checks Bearer TEST_M5BANK_KEY_123.
   - Validation: Parses JSON against SensorData model (required fields: partner, companyId, facilityId, assetId, sensorId, measurementType, unit, value, periodStart, periodEnd).
   - Errors: 401 for bad auth, 400 for missing fields or invalid JSON, 405 for non-POST.
   - Success: Logs in PDF format (e.g., [M5Bank Intake Test] partner=Kisosen Energy...), returns 200 with {"status": "ok", "received": true, ...}.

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

