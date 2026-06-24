from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ProductCreate(BaseModel):
    title: str
    description: Optional[str] = None
    price: float
    compare_at_price: Optional[float] = None
    sku: Optional[str] = None
    quantity: int = 0
    product_type: Optional[str] = None
    brand: Optional[str] = None
    tags: Optional[str] = None
    category: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    images: Optional[List[str]] = None
    is_featured: bool = False
    status: str = "draft"
    seo_title: Optional[str] = None
    seo_keywords: Optional[str] = None
    seo_description: Optional[str] = None


class ProductUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    compare_at_price: Optional[float] = None
    sku: Optional[str] = None
    quantity: Optional[int] = None
    product_type: Optional[str] = None
    brand: Optional[str] = None
    tags: Optional[str] = None
    category: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    images: Optional[List[str]] = None
    is_featured: Optional[bool] = None
    status: Optional[str] = None
    seo_title: Optional[str] = None
    seo_keywords: Optional[str] = None
    seo_description: Optional[str] = None


class ProductResponse(BaseModel):
    id: int
    vendor_id: int
    title: str
    description: Optional[str] = None
    price: float
    compare_at_price: Optional[float] = None
    sku: Optional[str] = None
    quantity: int
    product_type: Optional[str] = None
    brand: Optional[str] = None
    tags: Optional[str] = None
    category: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    images: Optional[List[str]] = None
    is_featured: bool
    status: str
    approval_status: str
    shopify_product_id: Optional[str] = None
    shopify_variant_id: Optional[str] = None
    seo_title: Optional[str] = None
    seo_keywords: Optional[str] = None
    seo_description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
