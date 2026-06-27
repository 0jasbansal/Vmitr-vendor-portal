from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base

class VendorOrder(Base):
    __tablename__ = "vendor_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendors.id"), nullable=False, index=True)
    order_name: Mapped[str] = mapped_column(String(100), nullable=False)
    customer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    shipping_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    shipping_address1: Mapped[str | None] = mapped_column(Text, nullable=True)
    shipping_address2: Mapped[str | None] = mapped_column(Text, nullable=True)
    shipping_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    shipping_province: Mapped[str | None] = mapped_column(String(100), nullable=True)
    shipping_zip: Mapped[str | None] = mapped_column(String(20), nullable=True)
    shipping_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    shipping_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    subtotal_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    shipping_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    financial_status: Mapped[str] = mapped_column(String(20), default="pending")
    fulfillment_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    tracking_company: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tracking_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tracking_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    shopify_order_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    buyer_company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    buyer_gstin: Mapped[str | None] = mapped_column(String(50), nullable=True)
    confirmation_status: Mapped[str] = mapped_column(String(50), default="pending_call", server_default="pending_call")
    confirmation_call_sid: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_dropship: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    reseller_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    ordered_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=True)

class VendorOrderItem(Base):
    __tablename__ = "vendor_order_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendor_orders.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(100), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    shopify_line_item_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
