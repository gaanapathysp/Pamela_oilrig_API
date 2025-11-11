import uvicorn
from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import logging
import sys
import os
import json
import csv
from datetime import datetime, timezone
from dotenv import load_dotenv
from typing import Optional
import random
import uuid

# --- Configuration ---
load_dotenv()  # Load environment variables from .env file

# --- Simple "Database" Files ---
DB_FILE = "data/db.json"
LEDGER_FILE = "data/ledger.csv"

# --- Logging Setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout) # Output to console
    ]
)
logger = logging.getLogger(__name__)

# --- API Key Setup ---
EXPECTED_API_KEY_PREFIX = "Bearer TEST_CREDAINRWA_KEY" # Per CredainRWA spec
EXPECTED_API_KEY_FULL = os.getenv("CREDAINRWA_API_KEY", "TEST_CREDAINRWA_KEY_123")
if EXPECTED_API_KEY_FULL == "TEST_CREDAINRWA_KEY_123":
    logger.warning("Using fallback API key. Create a .env file with CREDAINRWA_API_KEY for better security.")

app = FastAPI(
    title="CredainRWA Stage 1.5 Intake Stub",
    description="A clone of the CredainRWA energy asset intake stub for testing.",
    version="1.5.0"
)

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins (for simple testing)
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# --- Pydantic Data Models ---

# Model for the RAW sensor data (matches CredainRWA "Stage One")
class SensorData(BaseModel):
    partner: str = Field(..., description="Partner name, e.g. Kisosen Energy")
    companyId: str = Field(..., alias="CredainRWAId", description="CredainRWA ID, e.g. KISOSEN-001")
    facilityId: str
    assetId: str
    sensorId: str
    measurementType: str
    unit: str
    value: float
    periodStart: str
    periodEnd: str
    metadata: Optional[dict] = None

    class Config:
        populate_by_name = True

# Model for the ENRICHED "Stage Two" data (matches CredainRWA video)
class AssetData(BaseModel):
    assetName: str
    ledgerCode: str
    msClass: str
    masterTitleId: str
    tokenId: str
    siteName: str
    facilityId: str # We'll keep this as the link
    latitude: float
    longitude: float
    utilization: float
    sensorType: str
    # This will hold the original raw data
    lastReading: SensorData

# --- Mock "Flat-File" Database Functions ---

def get_db():
    """Reads the JSON 'database' file."""
    if not os.path.exists(DB_FILE):
        return {"assets": {}}
    try:
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {"assets": {}} # Return empty if file is corrupt

def save_db(db_data):
    """Saves the JSON 'database' file."""
    try:
        with open(DB_FILE, 'w') as f:
            json.dump(db_data, f, indent=2)
    except IOError as e:
        logger.error(f"Could not write to db.json: {e}")

def write_to_ledger(ledger_code: str, asset_name: str, value: float, unit: str):
    """Appends a new line to the mock CSV 'ledger'."""
    file_exists = os.path.isfile(LEDGER_FILE)
    try:
        with open(LEDGER_FILE, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists or os.path.getsize(LEDGER_FILE) == 0:
                writer.writerow(["Timestamp", "LedgerCode", "Asset", "Value", "Unit"]) # Header
            
            writer.writerow([
                datetime.now(timezone.utc).isoformat(),
                ledger_code,
                asset_name,
                value,
                unit
            ])
    except IOError as e:
        logger.error(f"Could not write to ledger.csv: {e}")

# --- "Stage 1.5" Mock 818Agent ---

def run_mock_818_agent(raw_data: SensorData, db_data: dict) -> AssetData:
    """
    This is our "Stage 1.5" mock processor.
    It takes raw sensor data and "enriches" it to create the "Stage Two" fields.
    """
    logger.info(f"Running mock 818Agent for asset: {raw_data.assetId}")
    
    # Use facilityId as the unique key for our mock DB
    key = raw_data.facilityId
    
    # Check if we've "registered" this asset before
    if key in db_data.get("assets", {}):
        # If yes, just update the utilization and last reading
        asset = AssetData(**db_data["assets"][key]) # Load from DB
        asset.utilization = round(raw_data.value / 600 * 100, 2) # Mock utilization
        asset.lastReading = raw_data
        
    else:
        # If no, "register" it! Create all the mock fields.
        asset = AssetData(
            assetName=f"{raw_data.partner} Asset",
            ledgerCode=f"AFC-{random.randint(100, 999)}",
            msClass=f"M{random.choice([1, 2, 2, 3])}",
            masterTitleId=f"TC-TRANS-{random.randint(1000, 9999)}",
            tokenId=str(uuid.uuid4()).split('-')[0].upper(), # Generate a mock token
            siteName=f"{raw_data.facilityId.split('-')[0].title()} Site",
            facilityId=raw_data.facilityId,
            latitude=round(random.uniform(25.0, 45.0), 4),
            longitude=round(random.uniform(-110.0, -80.0), 4),
            utilization=round(raw_data.value / 600 * 100, 2), # Mock utilization
            sensorType=raw_data.measurementType.split('_')[0].title(),
            lastReading=raw_data
        )

    # "Save" the new/updated asset to our mock DB
    db_data["assets"][key] = asset.model_dump()
    
    # "Write" to our mock ledger
    write_to_ledger(asset.ledgerCode, asset.assetName, raw_data.value, raw_data.unit)
    
    return asset

# --- API Key Dependency ---
async def get_api_key(authorization: Optional[str] = Header(None)):
    if authorization is None:
        logger.warning("Auth error: No Authorization header provided.")
        raise HTTPException(status_code=401, detail={"error": "Unauthorized"})
    
    if not authorization.startswith(EXPECTED_API_KEY_PREFIX):
        logger.warning(f"Auth error: Header does not start with required prefix.")
        raise HTTPException(status_code=401, detail={"error": "Unauthorized"})
    
    if authorization != f"Bearer {EXPECTED_API_KEY_FULL}":
         logger.warning(f"Auth error: Invalid full API Key provided.")
         raise HTTPException(status_code=401, detail={"error": "Unauthorized"})
    
    return True

# --- API Endpoint ---
@app.post("/intake/test", response_model=AssetData)
async def post_intake_data(
    data: SensorData, # We'll take one record at a time for the "live feed"
    request: Request,
    is_authenticated: bool = Depends(get_api_key)
):
    """
    CredainRWA Stage 1.5 Intake Stub:
    1. Validates Auth (via Depends)
    2. Validates JSON (via SensorData model)
    3. Runs the "Mock 818Agent" to enrich data
    4. Saves to db.json and ledger.csv
    5. Returns the FULL "Stage Two" AssetData
    """
    
    client_host = request.client.host if request.client else "unknown"
    
    # Log the "Stage One" intake
    log_message = (
        f"[CredainRWA Intake Test] "
        f"partner={data.partner} "
        f"companyId={data.companyId} "
        f"value={data.value} "
        f"payload={data.model_dump_json(by_alias=True)}"
    )
    logger.info(log_message)

    # Load our "database"
    db_data = get_db()
    
    # Run our "Stage 1.5" mock processor
    enriched_data = run_mock_818_agent(data, db_data)
    
    # Save our "database"
    save_db(db_data)
    
    # Return the FULL "Stage Two" data (matches CredainRWA video)
    return enriched_data

@app.get("/")
def read_root():
    return {"hello": "Welcome to the CredainRWA 'Stage 1.5' Intake Stub API. POST data to /intake/test"}

# --- Exception Handlers ---
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    missing_fields = []
    
    for error in errors:
        if error['type'] == 'missing':
            missing_fields.extend(error['loc'][1:]) # Add field name
    
    if missing_fields:
        return JSONResponse(
            status_code=400,
            content={"error": "Missing required fields", "missing": list(set(missing_fields))}
        )
    
    return JSONResponse(
        status_code=400,
        content={"error": "Invalid JSON body", "detail": exc.errors()}
    )

if __name__ == "__main__":
    print("Run this app with the 'credainnet.sh' script or:")
    print("conda run -n kosha uvicorn main:app --host 0.0.0.0 --port 8000 --reload")