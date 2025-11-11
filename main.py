import uvicorn
from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import logging
import sys
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from typing import Optional

# --- Configuration ---
load_dotenv()  # Load environment variables from .env file

# Set up a simple logger to print to console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout) # Output to console
    ]
)
logger = logging.getLogger(__name__)

# Our API key is now loaded from .env
EXPECTED_API_KEY_PREFIX = "Bearer TEST_M5BANK_KEY" # Per M5 spec
EXPECTED_API_KEY_FULL = os.getenv("M5_API_KEY", "TEST_M5BANK_KEY_123")
if EXPECTED_API_KEY_FULL == "TEST_M5BANK_KEY_123":
    logger.warning("Using fallback API key. Create a .env file with M5_API_KEY for better security.")


app = FastAPI(
    title="M5Bank Stage One Intake Stub",
    description="A clone of the M5Bank Kisosen Energy intake stub for testing.",
    version="0.1.0"
)

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins (for simple testing)
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# --- Pydantic Data Model ---
# This schema is based *exactly* on Page 2 of the M5 spec
class SensorData(BaseModel):
    partner: str
    # M5 doc has M5BankId in sample, but companyId in schema.
    # Using companyId based on schema / "required fields" list
    companyId: str = Field(..., alias="M5BankId", description="M5Bank ID, e.g. KISOSEN-001") # FIX: Corrected alias 'M5Bankld' to 'M5BankId'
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
        populate_by_name = True # Allows using 'M5Bankld' in JSON

# --- Dependency for API Key ---
# Updated to match M5 Spec (Page 2, Section 3.1)
async def get_api_key(authorization: Optional[str] = Header(None)):
    if authorization is None:
        logger.warning("Auth error: No Authorization header provided.")
        raise HTTPException(
            status_code=401,
            detail={"error": "Unauthorized"}
        )
    
    # M5 Spec: "reject any request where the header does not start with: Bearer TEST_M5BANK_KEY"
    if not authorization.startswith(EXPECTED_API_KEY_PREFIX):
        logger.warning(f"Auth error: Header does not start with required prefix.")
        raise HTTPException(
            status_code=401,
            detail={"error": "Unauthorized"}
        )
    
    # We can also check the full key for our own testing
    if authorization != f"Bearer {EXPECTED_API_KEY_FULL}":
         logger.warning(f"Auth error: Invalid full API Key provided.")
         # Note: M5 spec only requires the prefix check for Stage One.
         # We'll be strict for our test.
         raise HTTPException(
            status_code=401,
            detail={"error": "Unauthorized"}
        )
    
    return True

# --- API Endpoint ---
# Per M5 Spec (Page 2, Section 3)
@app.post("/intake/test")
async def post_intake_data(
    data: list[SensorData], # M5 Samples are single, but we'll allow lists for file upload
    request: Request,
    is_authenticated: bool = Depends(get_api_key) # Runs our auth check
):
    """
    M5 Stage One Intake Stub:
    1. Validates Auth (via Depends)
    2. Validates JSON (via SensorData model)
    3. Logs the payload (per M5 spec)
    4. Returns a success response
    """
    
    client_host = request.client.host if request.client else "unknown"
    
    logger.info(f"DATA_INTAKE: client={client_host} received {len(data)} sensor reading(s).")

    # Log the payload, just like the M5 spec (Page 5, Section 6)
    for item in data:
        log_message = (
            f"[M5Bank Intake Test] "
            f"partner={item.partner} "
            f"companyId={item.companyId} "
            f"facilityId={item.facilityId} "
            f"assetId={item.assetId} "
            f"sensorId={item.sensorId} "
            f"measurement={item.measurementType} "
            f"value={item.value} "
            f"payload={item.model_dump_json(by_alias=True)}"
        )
        logger.info(log_message)

    # 5. On Success (M5 Spec, Page 4, Section 5)
    return {
        "status": "ok",
        "received": True,
        "message": "Test payload accepted by M5Bank intake stub.",
        "ingestTimestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/")
def read_root():
    return {"hello": "Welcome to the M5Bank Intake Stub API. POST data to /intake/test"}

# Handle Pydantic Validation Errors to match M5 spec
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
        # M5 Spec (Page 4, Section 4)
        return JSONResponse(
            status_code=400,
            content={"error": "Missing required fields", "missing": list(set(missing_fields))}
        )
    
    # Generic validation error
    return JSONResponse(
        status_code=400,
        content={"error": "Invalid JSON body", "detail": exc.errors()}
    )

if __name__ == "__main__":
    print("Run this app with the 'credainnet.sh' script or:")
    print("uvicorn main:app --host 0.0.0.0 --port 8000 --reload")