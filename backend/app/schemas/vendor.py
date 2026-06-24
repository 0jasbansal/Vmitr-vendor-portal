from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class VendorBusinessDetailsResponse(BaseModel):
    id: int
    vendor_id: int
    business_name: Optional[str] = None
    business_type: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    business_address: Optional[str] = None
    business_city: Optional[str] = None
    business_state: Optional[str] = None
    business_zip: Optional[str] = None
    business_country: Optional[str] = None
    pickup_address: Optional[str] = None
    pickup_city: Optional[str] = None
    pickup_state: Optional[str] = None
    pickup_zip: Optional[str] = None
    bank_account_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    bank_ifsc: Optional[str] = None
    bank_account_type: Optional[str] = None
    upi_id: Optional[str] = None

    class Config:
        from_attributes = True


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


class VendorUpdateProfile(BaseModel):
    shop_name: str
    owner_name: str
    phone: Optional[str] = None


class VendorUpdateBusiness(BaseModel):
    business_name: Optional[str] = None
    business_type: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    business_address: Optional[str] = None
    business_city: Optional[str] = None
    business_state: Optional[str] = None
    business_zip: Optional[str] = None
    business_country: Optional[str] = None


class VendorUpdateBank(BaseModel):
    bank_account_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    bank_ifsc: Optional[str] = None
    bank_account_type: Optional[str] = None
    upi_id: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
