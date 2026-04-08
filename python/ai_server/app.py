import os
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Request, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from cachetools import TTLCache
from models import (
    ClientCreate,
    BookingCreate,
    PaymentCreate,
    ExpenseCreate,
    TravelOffer,
    SyncOffersResponse,
    GenerateRequest,
    GenerateResponse,
)
from bc_client import BCClient
from ai import generate_itinerary
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Security Config
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-very-secret-key-for-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Mock User Database for Demo (In Production, use Business Central or a separate DB)
FAKE_USERS_DB = {
    "admin": {"username": "admin", "password_hash": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6L2eK3001v6E1V1u", "role": "Admin"},
    "agent": {"username": "agent", "password_hash": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6L2eK3001v6E1V1u", "role": "Agent"},
}

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Cache (In-memory, 10 mins TTL)
offer_cache = TTLCache(maxsize=100, ttl=600)

app = FastAPI(title="ERP-AI Integration", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bc_client = BCClient()

# --- AUTH HELPERS ---

def get_user(username: str):
    return FAKE_USERS_DB.get(username)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        role: str = payload.get("role")
        if username is None or role is None:
            raise credentials_exception
        return {"username": username, "role": role}
    except JWTError:
        raise credentials_exception

def check_role(required_roles: List[str]):
    async def role_checker(current_user: Dict = Depends(get_current_user)):
        if current_user["role"] not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted for role: {current_user['role']}"
            )
        return current_user
    return role_checker

# --- AUTH ENDPOINTS ---

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = get_user(form_data.username)
    if not user or not pwd_context.verify(form_data.password, user["password_hash"]):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    
    access_token = create_access_token(data={"sub": user["username"], "role": user["role"]})
    return {"access_token": access_token, "token_type": "bearer", "role": user["role"]}

# --- PROTECTED ERP ENDPOINTS ---

@app.get("/api/clients")
async def get_clients(
    top: int = Query(20, ge=1),
    skip: int = Query(0, ge=0),
    user: Dict = Depends(check_role(["Admin", "Agent"]))
):
    try:
        # Note: BC Travel Client table doesn't have 'blocked' or 'agency_id' yet
        # If you add them to AL, you can enable filtering here
        filter_str = ""
            
        clients = bc_client.get_list("TravelClientAPI", top=top, skip=skip, filter_str=filter_str)
        return {"clients": clients}
    except Exception as e:
        logger.error(f"Error fetching clients: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/clients")
async def create_client(
    client: ClientCreate,
    user: Dict = Depends(check_role(["Admin"]))
):
    try:
        # NOTICE: No ID generation in Python. BC No. Series handles it.
        payload = {
            "name": client.name,
            "email": client.email,
            "phone": client.phone,
            "country": client.country,
            "notes": client.notes
        }
        return bc_client.create("TravelClientAPI", payload)
    except Exception as e:
        logger.error(f"Error creating client: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/bookings")
async def get_bookings(
    top: int = Query(20),
    skip: int = Query(0),
    user: Dict = Depends(check_role(["Admin", "Agent"]))
):
    try:
        bookings = bc_client.get_list("TravelBookingAPI", top=top, skip=skip)
        return {"bookings": bookings}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/bookings")
async def create_booking(
    booking: BookingCreate,
    user: Dict = Depends(check_role(["Admin", "Agent"]))
):
    try:
        payload = {
            "clientNo": booking.clientNo,
            "tripName": booking.tripName,
            "startDate": booking.startDate.isoformat(),
            "endDate": booking.endDate.isoformat(),
            "amount": booking.amount,
            "notes": booking.notes
        }
        return bc_client.create("TravelBookingAPI", payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- INVOICING & QUOTES ---

@app.get("/api/quotes")
async def get_quotes(top: int = 20, skip: int = 0, user: Dict = Depends(check_role(["Admin", "Agent", "Accountant"]))):
    try:
        return {"quotes": bc_client.get_list("TravelQuoteAPI", top=top, skip=skip)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/quotes")
async def create_quote(payload: Dict, user: Dict = Depends(check_role(["Admin", "Agent"]))):
    try:
        return bc_client.create("TravelQuoteAPI", payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/invoices")
async def get_invoices(top: int = 20, skip: int = 0, user: Dict = Depends(check_role(["Admin", "Accountant"]))):
    try:
        return {"invoices": bc_client.get_list("TravelInvoiceAPI", top=top, skip=skip)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- INVENTORY & SERVICES ---

@app.get("/api/services")
async def get_services(top: int = 50, skip: int = 0, user: Dict = Depends(get_current_user)):
    try:
        return {"services": bc_client.get_list("TravelServiceAPI", top=top, skip=skip)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.patch("/api/services/{service_id}")
async def update_service(service_id: str, payload: Dict, user: Dict = Depends(check_role(["Admin"]))):
    try:
        return bc_client.update("TravelServiceAPI", service_id, payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- PAYMENTS ---

@app.get("/api/payments")
async def get_payments(
    top: int = Query(20),
    skip: int = Query(0),
    user: Dict = Depends(check_role(["Admin", "Agent", "Accountant"]))
):
    try:
        payments = bc_client.get_list("TravelPaymentAPI", top=top, skip=skip)
        return {"payments": payments}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/payments")
async def create_payment(
    payment: PaymentCreate,
    user: Dict = Depends(check_role(["Admin", "Agent"]))
):
    try:
        payload = {
            "clientNo": payment.clientNo,
            "bookingId": payment.bookingId,
            "amount": payment.amount,
            "method": payment.method,
            "date": payment.date.isoformat()
        }
        return bc_client.create("TravelPaymentAPI", payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- EXPENSES ---

@app.get("/api/expenses")
async def get_expenses(
    top: int = Query(20),
    skip: int = Query(0),
    user: Dict = Depends(check_role(["Admin", "Accountant"]))
):
    try:
        expenses = bc_client.get_list("TravelExpenseAPI", top=top, skip=skip)
        return {"expenses": expenses}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/expenses")
async def create_expense(
    expense: ExpenseCreate,
    user: Dict = Depends(check_role(["Admin", "Agent", "Accountant"]))
):
    try:
        payload = {
            "type": expense.type,
            "amount": expense.amount,
            "date": expense.date.isoformat(),
            "description": expense.description
        }
        return bc_client.create("TravelExpenseAPI", payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- FINANCIAL DASHBOARD ---

<<<<<<< HEAD
@app.get("/api/financial/summary")
async def get_financial_summary(user: Dict = Depends(check_role(["Admin", "Accountant"]))):
=======
# --- SERVICES ---

@app.get("/api/services")
def get_services(company_name: str | None = None):
    try:
        bc = BCClient(company_name=company_name)
        services = bc.travel_services()
        return {"services": services}
    except Exception as e:
        logger.error(f"Error fetching services: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# --- AI ITINERARY ---

@app.post("/generate", response_model=GenerateResponse)
def generate(req: GenerateRequest):
    logger.info(f"Generate itinerary for client: {req.client.no}")
>>>>>>> e174f9fb38b67c6127b32fa476cf9c9a777a50fe
    try:
        return bc_client.get_financial_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- STAFF MANAGEMENT ---

@app.get("/api/staff")
async def get_staff(user: Dict = Depends(check_role(["Admin"]))):
    # In a real app, this would fetch from a 'Staff' table in BC or a separate DB
    return {"staff": list(FAKE_USERS_DB.values())}

# --- CACHED ENDPOINTS ---

@app.get("/api/sync-offers", response_model=SyncOffersResponse)
async def sync_offers():
    # Check Cache first
    if "offers" in offer_cache:
        logger.info("Serving offers from cache")
        return SyncOffersResponse(offers=offer_cache["offers"])

    try:
        endpoint = os.getenv("BC_TRAVEL_OFFERS_ENDPOINT", "TravelOfferAPI")
        raw_offers = bc_client.get_list(endpoint, top=50)
        
        offers = []
        for raw in raw_offers:
            offers.append(TravelOffer(
                id=str(raw.get("id") or raw.get("no")),
                title=raw.get("title") or "Travel Offer",
                destination=raw.get("destination"),
                summary=raw.get("summary"),
                duration_days=raw.get("durationdays"),
                price=raw.get("price"),
                currency=raw.get("currencycode"),
                highlights=[]
            ))
        
        offer_cache["offers"] = offers
        return SyncOffersResponse(offers=offers)
    except Exception as e:
        logger.error(f"Error syncing offers: {e}")
        return SyncOffersResponse(offers=[])

@app.post("/api/generate-itinerary", response_model=GenerateResponse)
async def generate_itinerary_api(req: GenerateRequest, user: Dict = Depends(check_role(["Admin", "Agent"]))):
    try:
        return generate_itinerary(req)
    except Exception as e:
        logger.error(f"Error in generate_itinerary_api: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# --- EXCEPTION HANDLING ---

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"message": "System Error", "detail": str(exc)},
    )

