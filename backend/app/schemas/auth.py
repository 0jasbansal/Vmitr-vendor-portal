from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime


class RegisterRequest(BaseModel):
    email: str
    password: str
    shop_name: str
    owner_name: str
    phone: str
    business_name: str
    business_type: str
    gst_number: str
    pan_number: str
    business_address: str
    business_city: str
    business_state: str
    business_zip: str
    business_country: str = "India"
    pickup_address: Optional[str] = None
    pickup_city: Optional[str] = None
    pickup_state: Optional[str] = None
    pickup_zip: Optional[str] = None
    bank_account_name: str
    bank_account_number: str
    bank_name: str
    bank_branch: Optional[str] = None
    bank_ifsc: str
    bank_account_type: str = "savings"
    upi_id: Optional[str] = None

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class RegisterResponse(BaseModel):
    message: str
    vendor_id: int


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    vendor: "VendorResponse"


class VendorResponse(BaseModel):
    id: int
    email: str
    shop_name: str
    owner_name: str
    phone: Optional[str] = None
    status: str
    commission_rate: Optional[float] = None
    business_details_complete: bool = False
    bank_details_complete: bool = False
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True
