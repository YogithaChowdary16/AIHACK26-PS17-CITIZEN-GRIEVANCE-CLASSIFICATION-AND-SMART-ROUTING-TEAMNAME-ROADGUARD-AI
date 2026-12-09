from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=6, max_length=100)
    phone: Optional[str] = ""
    district: Optional[str] = "Vijayawada"
    area: Optional[str] = "Benz Circle"
    role: Optional[str] = "citizen"
    department: Optional[str] = "Municipal"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    user_id: int


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=300)
    description: str = Field(..., min_length=5, max_length=5000)
    district: str = Field(..., min_length=2, max_length=100)
    area: str = Field(..., min_length=2, max_length=100)
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class ComplaintStatusUpdate(BaseModel):
    status: str  # Pending, Processing, Awaiting Information, Resolved
    remarks: Optional[str] = ""


class ComplaintReassign(BaseModel):
    department: str
    reason: str = "Admin manual reassignment"


class PriorityOverride(BaseModel):
    priority: str  # HIGH, MEDIUM, LOW
    reason: str


class FeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = ""


class ReopenRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)
