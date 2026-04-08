from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field


class Client(BaseModel):
    id: Optional[str] = Field(None, alias="no", description="Client unique identifier (assigned by BC)")
    name: str = Field(..., description="Client full name")
    email: Optional[str] = Field(None, description="Client email")
    phone: Optional[str] = Field(None, description="Client phone number")
    country: Optional[str] = Field(None, description="Client country")
    notes: Optional[str] = Field(None, description="Additional notes")
    preferences: Optional[str] = Field(None, description="Client travel preferences")

    class Config:
        populate_by_name = True


class ClientCreate(BaseModel):
    name: str = Field(..., description="Client full name")
    email: Optional[str] = Field(None, description="Client email")
    phone: Optional[str] = Field(None, description="Client phone number")
    country: Optional[str] = Field(None, description="Client country")
    notes: Optional[str] = Field(None, description="Additional notes")


class Booking(BaseModel):
    bookingid: Optional[str] = None
    clientno: str
    tripname: str
    startdate: date
    enddate: date
    amount: float
    notes: Optional[str] = None


class BookingCreate(BaseModel):
    clientNo: str
    tripName: str
    startDate: date
    endDate: date
    amount: float
    notes: Optional[str] = None


class Payment(BaseModel):
    paymentid: Optional[str] = None
    clientno: str
    bookingid: str
    amount: float
    method: str  # cash, card, transfer
    date: date


class PaymentCreate(BaseModel):
    clientNo: str
    bookingId: str
    amount: float
    method: str
    date: date


class Expense(BaseModel):
    expenseid: Optional[str] = None
    type: str  # Hotel, Transport, etc.
    amount: float
    date: date
    description: Optional[str] = None


class ExpenseCreate(BaseModel):
    type: str
    amount: float
    date: date
    description: Optional[str] = None


class TravelService(BaseModel):
    code: str
    name: str
    destination: Optional[str] = None
    type: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    latitude: Optional[float] = 0.0
    longitude: Optional[float] = 0.0
    description: Optional[str] = None


class Reservation(BaseModel):
    reservation_no: str = Field(..., alias="reservationNo")
    status: Optional[str] = None

    class Config:
        populate_by_name = True


class ItineraryItem(BaseModel):
    time: Optional[str] = Field(None, description="Estimated time (e.g., 09:00)")
    title: str
    description: str
    location: Optional[str] = Field(None, description="Place name")
    latitude: float = 0.0
    longitude: float = 0.0
    tips: Optional[str] = Field(None, description="Local tips")


class ItineraryDay(BaseModel):
    day: int
    theme: Optional[str] = Field(None, description="Theme of the day")
    items: List[ItineraryItem]


class GenerateRequest(BaseModel):
    client: Client
    reservation: Reservation
    services: List[TravelService] = []
    days: Optional[int] = None
    budget: Optional[float] = None
    theme: Optional[str] = "Adventure"
    preferences: Optional[str] = None


class GenerateResponse(BaseModel):
    client_id: Optional[str] = Field(None, alias="clientId")
    reservation_no: Optional[str] = Field(None, alias="reservationNo")
    title: Optional[str] = Field(None, description="Itinerary Title")
    summary: Optional[str] = Field(None, description="Brief overview")
    days: List[ItineraryDay]
    recommendations: Optional[List[str]] = Field(None, description="General recommendations")
    source: str = Field(..., description="Source of generation: 'ai' or 'fallback'")

    class Config:
        populate_by_name = True


class TravelOffer(BaseModel):
    id: str
    title: str
    destination: Optional[str] = None
    summary: Optional[str] = None
    duration_days: Optional[int] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    highlights: List[str] = []


class SyncOffersResponse(BaseModel):
    offers: List[TravelOffer]


class GenerateItineraryRequest(BaseModel):
    travel_offer_id: str = Field(..., alias="travelOfferId")


class PremiumItineraryResponse(BaseModel):
    offer: TravelOffer
    plan: GenerateResponse
    source: str
