# M5Bank Stage One Prototype - How It Works

High-Level Architecture Overview

This is a simple client-server setup for a demo/prototype oilfield micro-grid sensor data intake system. It is designed to be a 1:1 implementation of the "M5Bank Enterprise Business (Kisosen Energy) Intake – Stage One" specification from the PDF.

It allows partners like Kisosen Energy to POST sensor readings (e.g., power output, gas flow) to a test API endpoint. The API validates the data, logs it, and returns a success/error response. This is a stub for testing, with no database or production features yet.

Components:

- Control Script (credainnet.sh): A Bash script to manage the backend server (setup, start, stop, logs).

- Backend (main.py): A FastAPI server that provides the /intake/test API endpoint. It handles authentication, data validation (against the M5 spec), and logging.

- Frontend (index.html): A static HTML/JS page that simulates a data feed of sensor readings and sends them to the API, updating a dashboard.

Data Flow:

1. User opens index.html and starts the simulated feed.
2. Frontend generates sample sensor data (e.g., power output from a genset).
3. Frontend sends HTTP POST requests to the main.py backend at /intake/test.
4. Backend validates auth, JSON, and required fields; logs successful payloads; returns response.
5. Frontend updates the dashboard with results.

Key Technologies:

- Backend: Python + FastAPI (with Uvicorn for serving), Pydantic for data validation.
- Frontend: HTML/JS (with Tailwind CSS for styling).
- Communication: HTTP POST requests (JSON) over localhost.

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

On Error: If it receives a 400 (Bad Request) or 401 (Unauthorized), it logs the error from the API (e.g., "API Error: Missing required fields") and updates the dashboard status.

The "Last Received Data" box is updated with the raw JSON of the last processed item.

6. Monitoring & Control:

Run ./credainnet.sh logs → View the live m5_api.log file to see the data being ingested by the backend.

Run ./credainnet.sh status → Check if the server process is running.

Run ./credainnet.sh stop → Finds the PID in m5_api.pid and stops the server.

Key Points

No Database: This is a "stub." All data is "persisted" by logging it to m5_api.log. This perfectly follows the "Stage One" spec.

Local Only: The entire system runs on localhost.

File-Based Intake: This is a test harness, not a live simulation. It's designed to test the intake and validation of a complete file, which is a more realistic test.

