from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    title: str
    sku: Optional[str] = None
    quantity: int
    price: float
    total_price: float

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    id: int
    vendor_id: int
    order_name: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    shipping_name: Optional[str] = None
    shipping_address1: Optional[str] = None
    shipping_address2: Optional[str] = None
    shipping_city: Optional[str] = None
    shipping_province: Optional[str] = None
    shipping_zip: Optional[str] = None
    shipping_country: Optional[str] = None
    shipping_phone: Optional[str] = None
    buyer_company: Optional[str] = None
    buyer_gstin: Optional[str] = None
    total_price: float
    subtotal_price: float
    shipping_price: float
    financial_status: str
    fulfillment_status: Optional[str] = None
    status: str
    tracking_company: Optional[str] = None
    tracking_number: Optional[str] = None
    tracking_url: Optional[str] = None
    notes: Optional[str] = None
    is_dropship: bool = False
    reseller_id: Optional[int] = None
    reseller_shop_name: Optional[str] = None
    ordered_at: Optional[datetime] = None
    items: List[OrderItemResponse] = []

    class Config:
        from_attributes = True


class FulfillmentUpdate(BaseModel):
    status: str
    tracking_company: Optional[str] = None
    tracking_number: Optional[str] = None
    tracking_url: Optional[str] = None
