from __future__ import annotations
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base

class VendorReturn(Base):
    __tablename__ = "vendor_returns"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendors.id"), nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendor_orders.id"), nullable=False)
    order_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="requested")
    admin_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    refund_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    # Shiprocket and product linkage extensions
    product_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sku: Mapped[str | None] = mapped_column(String(100), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    shiprocket_order_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    shiprocket_shipment_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    shiprocket_awb: Mapped[str | None] = mapped_column(String(50), nullable=True)
    shiprocket_label_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    shiprocket_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    return_type: Mapped[str] = mapped_column(String(50), default="refund", server_default="refund")
    damaged_photo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
