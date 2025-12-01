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
LEDGER_DIR = "data/ledgers"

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

# Model for Company registration request
class CompanyCreate(BaseModel):
    name: str = Field(..., description="Company name")
    description: Optional[str] = Field(default=None, description="Company description")

# Model for Company response
class Company(BaseModel):
    id: Optional[str] = Field(default=None, description="Unique company identifier")
    name: str = Field(..., description="Company name")
    description: Optional[str] = Field(default=None, description="Company description")
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat(), description="Registration timestamp")
    status: str = Field(default="active", description="Company status")

# Model for the RAW sensor data (matches CredainRWA "Stage One")
class SensorData(BaseModel):
    partner: str = Field(..., description="Partner name, e.g. Kisosen Energy")
    companyId: str = Field(..., alias="CredainRWAId", description="CredainRWA ID, e.g. KISOSEN-001")
    company_id: str = Field(..., description="Company identifier for data association")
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
    company_id: str # Associate asset with company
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
        return {"companies": {}, "assets": {}}
    try:
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {"companies": {}, "assets": {}} # Return empty if file is corrupt

def save_db(db_data):
    """Saves the JSON 'database' file."""
    try:
        with open(DB_FILE, 'w') as f:
            json.dump(db_data, f, indent=2)
    except IOError as e:
        logger.error(f"Could not write to db.json: {e}")

def write_to_ledger(company_id: str, ledger_code: str, asset_name: str, value: float, unit: str):
    """Appends a new line to the company-specific CSV 'ledger'."""
    # Ensure ledger directory exists
    os.makedirs(LEDGER_DIR, exist_ok=True)
    
    ledger_file = os.path.join(LEDGER_DIR, f"{company_id}.csv")
    file_exists = os.path.isfile(ledger_file)
    
    try:
        with open(ledger_file, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists or os.path.getsize(ledger_file) == 0:
                writer.writerow(["Timestamp", "LedgerCode", "Asset", "Value", "Unit"]) # Header
            
            writer.writerow([
                datetime.now(timezone.utc).isoformat(),
                ledger_code,
                asset_name,
                value,
                unit
            ])
    except IOError as e:
        logger.error(f"Could not write to ledger file for company {company_id}: {e}")

def get_company_ledger(company_id: str):
    """Reads the company-specific ledger file."""
    ledger_file = os.path.join(LEDGER_DIR, f"{company_id}.csv")
    if not os.path.exists(ledger_file):
        return []
    
    ledger_entries = []
    try:
        with open(ledger_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                ledger_entries.append(row)
    except IOError as e:
        logger.error(f"Could not read ledger file for company {company_id}: {e}")
    
    return ledger_entries

# --- "Stage 1.5" Mock 818Agent ---

def run_mock_818_agent(raw_data: SensorData, db_data: dict) -> AssetData:
    """
    This is our "Stage 1.5" mock processor.
    It takes raw sensor data and "enriches" it to create the "Stage Two" fields.
    Now company-scoped: assets are stored under their respective companies.
    """
    logger.info(f"Running mock 818Agent for asset: {raw_data.assetId} (company: {raw_data.company_id})")
    
    # Use facilityId as the unique key for our mock DB
    key = raw_data.facilityId
    
    # Initialize company assets if not exists
    if raw_data.company_id not in db_data.get("companies", {}):
        db_data["companies"][raw_data.company_id] = {"assets": {}}
    
    company_assets = db_data["companies"][raw_data.company_id]["assets"]
    
    # Check if we've "registered" this asset before for this company
    if key in company_assets:
        # If yes, just update the utilization and last reading
        asset = AssetData(**company_assets[key]) # Load from DB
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
            company_id=raw_data.company_id,
            latitude=round(random.uniform(25.0, 45.0), 4),
            longitude=round(random.uniform(-110.0, -80.0), 4),
            utilization=round(raw_data.value / 600 * 100, 2), # Mock utilization
            sensorType=raw_data.measurementType.split('_')[0].title(),
            lastReading=raw_data
        )

    # "Save" the new/updated asset to the company's assets
    company_assets[key] = asset.model_dump()
    
    # "Write" to the company-specific ledger
    write_to_ledger(raw_data.company_id, asset.ledgerCode, asset.assetName, raw_data.value, raw_data.unit)
    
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

# --- Bulk Upload Endpoint ---
@app.post("/intake/bulk")
async def post_bulk_intake(
    data: list[SensorData],
    request: Request,
    is_authenticated: bool = Depends(get_api_key)
):
    """
    Bulk upload endpoint: accepts an array of sensor readings.
    Processes each one through the mock 818Agent.
    Returns summary of all tokenized assets.
    """
    db_data = get_db()
    results = []
    
    for record in data:
        enriched = run_mock_818_agent(record, db_data)
        results.append(enriched.model_dump())
    
    save_db(db_data)
    
    logger.info(f"[Bulk Upload] Processed {len(data)} records")
    
    return {
        "message": f"Successfully processed {len(data)} records",
        "count": len(data),
        "assets": results
    }

# --- Get All Tokenized Assets ---
@app.get("/assets")
async def get_all_assets():
    """
    Returns all tokenized assets from all companies.
    No auth required for viewing.
    """
    db_data = get_db()
    all_assets = []
    
    # Collect assets from all companies
    for company_data in db_data.get("companies", {}).values():
        all_assets.extend(company_data.get("assets", {}).values())
    
    return {
        "count": len(all_assets),
        "assets": all_assets
    }

# --- Get Single Asset ---
@app.get("/assets/{facility_id}")
async def get_asset(facility_id: str):
    """
    Returns a single tokenized asset by facility ID.
    Searches across all companies.
    """
    db_data = get_db()
    
    # Search across all companies
    for company_data in db_data.get("companies", {}).values():
        asset = company_data.get("assets", {}).get(facility_id)
        if asset:
            return asset
    
    raise HTTPException(status_code=404, detail={"error": "Asset not found"})

# --- Company Management Endpoints ---

@app.post("/companies")
async def register_company(company_data: dict):
    """
    Register a new company in the system.
    """
    if 'name' not in company_data:
        raise HTTPException(status_code=400, detail={"error": "Company name is required"})
    
    db_data = get_db()
    
    # Generate ID
    company_id = f"COMP-{company_data['name'].replace(' ', '-').upper()}-{random.randint(100, 999)}"
    
    if company_id in db_data.get("companies", {}):
        # If collision, try again with different number
        company_id = f"COMP-{company_data['name'].replace(' ', '-').upper()}-{random.randint(100, 999)}"
    
    # Create company dict
    company = {
        "id": company_id,
        "name": company_data['name'],
        "description": company_data.get('description'),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "active"
    }
    
    # Initialize company structure
    db_data["companies"][company_id] = {
        "info": company,
        "assets": {}
    }
    
    save_db(db_data)
    
    logger.info(f"Registered new company: {company['name']} (ID: {company['id']})")
    
    return company

@app.get("/companies")
async def list_companies():
    """
    Returns all registered companies.
    """
    db_data = get_db()
    companies = []
    
    for company_id, company_data in db_data.get("companies", {}).items():
        company_info = company_data.get("info", {})
        company_info["asset_count"] = len(company_data.get("assets", {}))
        companies.append(company_info)
    
    return {
        "count": len(companies),
        "companies": companies
    }

@app.get("/companies/{company_id}")
async def get_company(company_id: str):
    """
    Returns company details and summary.
    """
    db_data = get_db()
    
    if company_id not in db_data.get("companies", {}):
        raise HTTPException(status_code=404, detail={"error": "Company not found"})
    
    company_data = db_data["companies"][company_id]
    company_info = company_data.get("info", {})
    company_info["asset_count"] = len(company_data.get("assets", {}))
    company_info["ledger_entries"] = len(get_company_ledger(company_id))
    
    return company_info

@app.get("/companies/{company_id}/assets")
async def get_company_assets(company_id: str):
    """
    Returns all assets for a specific company.
    """
    db_data = get_db()
    
    if company_id not in db_data.get("companies", {}):
        raise HTTPException(status_code=404, detail={"error": "Company not found"})
    
    company_assets = db_data["companies"][company_id].get("assets", {})
    assets = list(company_assets.values())
    
    return {
        "company_id": company_id,
        "count": len(assets),
        "assets": assets
    }

@app.get("/companies/{company_id}/ledger")
async def get_company_ledger_endpoint(company_id: str):
    """
    Returns the ledger entries for a specific company.
    """
    db_data = get_db()
    
    if company_id not in db_data.get("companies", {}):
        raise HTTPException(status_code=404, detail={"error": "Company not found"})
    
    ledger_entries = get_company_ledger(company_id)
    
    return {
        "company_id": company_id,
        "count": len(ledger_entries),
        "ledger": ledger_entries
    }

# --- Bulk Registration Endpoint (Companies & Devices) ---
@app.post("/register/bulk")
async def register_bulk(data: dict):
    """
    Bulk register companies and devices via file upload.
    Expected format:
    {
        "companies": [{"name": "...", "description": "..."}],
        "devices": [{"company_name": "...", "device_id": "...", "device_type": "...", "facility_id": "..."}]
    }
    """
    db_data = get_db()
    
    companies_registered = 0
    devices_registered = 0
    
    # Register companies
    companies = data.get("companies", [])
    company_name_to_id = {}  # Map names to IDs for device association
    
    for company in companies:
        if not company.get("name"):
            continue
            
        company_id = f"COMP-{company['name'].replace(' ', '-').upper()}-{random.randint(100, 999)}"
        
        # Check for collision
        while company_id in db_data.get("companies", {}):
            company_id = f"COMP-{company['name'].replace(' ', '-').upper()}-{random.randint(100, 999)}"
        
        company_obj = {
            "id": company_id,
            "name": company['name'],
            "description": company.get('description'),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "active"
        }
        
        db_data["companies"][company_id] = {
            "info": company_obj,
            "assets": {},
            "devices": {}
        }
        
        company_name_to_id[company['name']] = company_id
        companies_registered += 1
        logger.info(f"Registered company: {company['name']} (ID: {company_id})")
    
    # Build map of existing company names to IDs
    for cid, cdata in db_data.get("companies", {}).items():
        cname = cdata.get("info", {}).get("name")
        if cname:
            company_name_to_id[cname] = cid
    
    # Register devices
    devices = data.get("devices", [])
    for device in devices:
        company_name = device.get("company_name")
        device_id = device.get("device_id")
        
        if not company_name or not device_id:
            continue
        
        # Find company ID
        company_id = company_name_to_id.get(company_name)
        if not company_id:
            logger.warning(f"Device {device_id}: Company '{company_name}' not found")
            continue
        
        device_obj = {
            "device_id": device_id,
            "company_id": company_id,
            "device_type": device.get("device_type", "Unknown"),
            "facility_id": device.get("facility_id"),
            "status": "active",
            "registered_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Store device under company
        if "devices" not in db_data["companies"][company_id]:
            db_data["companies"][company_id]["devices"] = {}
        
        db_data["companies"][company_id]["devices"][device_id] = device_obj
        devices_registered += 1
        logger.info(f"Registered device: {device_id} for company {company_name}")
    
    save_db(db_data)
    
    return {
        "message": f"Registered {companies_registered} companies and {devices_registered} devices",
        "companies_registered": companies_registered,
        "devices_registered": devices_registered
    }

# --- Device Endpoints ---
@app.get("/devices")
async def list_all_devices():
    """
    Returns all registered devices across all companies.
    """
    db_data = get_db()
    all_devices = []
    
    for company_data in db_data.get("companies", {}).values():
        devices = company_data.get("devices", {})
        all_devices.extend(devices.values())
    
    return {
        "count": len(all_devices),
        "devices": all_devices
    }

@app.get("/companies/{company_id}/devices")
async def get_company_devices(company_id: str):
    """
    Returns all devices for a specific company.
    """
    db_data = get_db()
    
    if company_id not in db_data.get("companies", {}):
        raise HTTPException(status_code=404, detail={"error": "Company not found"})
    
    devices = db_data["companies"][company_id].get("devices", {})
    
    return {
        "company_id": company_id,
        "count": len(devices),
        "devices": list(devices.values())
    }

# --- Exception Handlers ---
# Temporarily disabled for debugging
# @app.exception_handler(RequestValidationError)
# async def validation_exception_handler(request: Request, exc: RequestValidationError):
#     # Skip validation for company registration endpoint
#     if request.url.path == "/companies":
#         return JSONResponse(
#             status_code=400,
#             content={"error": "Invalid request format"}
#         )
#     
#     errors = exc.errors()
#     missing_fields = []
#     
#     for error in errors:
#         if error['type'] == 'missing':
#             missing_fields.extend(error['loc'][1:]) # Add field name
#     
#     if missing_fields:
#         return JSONResponse(
#             status_code=400,
#             content={"error": "Missing required fields", "missing": list(set(missing_fields))}
#         )
#     
#     return JSONResponse(
#         status_code=400,
#         content={"error": "Invalid JSON body", "detail": exc.errors()}
#     )

if __name__ == "__main__":
    print("Run this app with the 'credainnet.sh' script or:")
    print("conda run -n kosha uvicorn main:app --host 0.0.0.0 --port 8000 --reload")