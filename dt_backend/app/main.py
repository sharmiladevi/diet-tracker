from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .models import DietEntry
from typing import List
import os
from dotenv import load_dotenv
from .services.sheets_service import SheetsService
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Create logger for this module
logger = logging.getLogger(__name__)

app = FastAPI(title="Diet Tracker API")

# Get CORS origins from environment variable
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")

# Initialize sheets service
sheets_service = SheetsService()
sheets_service.initialize("credentials/service-account.json")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,  # Use origins from environment variable
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for development
entries: List[DietEntry] = []

@app.get("/")
async def read_root():
    return {"message": "Welcome to Diet Tracker API"}

@app.post("/entries/", response_model=DietEntry)
async def create_entry(entry: DietEntry):
    logger.info(f"Received entry request: {entry.dict()}")
    try:
        entries.append(entry)
        # Save to Google Sheet
        sheets_service.save_entry_to_sheet(entry.family_member, entry.dict())
        logger.info("Successfully saved entry to sheet")
        return entry
    except Exception as e:
        logger.error(f"Error saving entry: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/entries/", response_model=List[DietEntry])
async def read_entries():
    return entries 