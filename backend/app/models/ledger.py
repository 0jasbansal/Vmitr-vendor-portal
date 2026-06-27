from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base

class VendorLedger(Base):
    __tablename__ = "vendor_ledger"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendors.id"), nullable=False, index=True)
    
    # Source linkages - at most one should be non-null per row
    order_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("vendor_orders.id"), nullable=True)
    return_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("vendor_returns.id"), nullable=True)
    withdrawal_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("withdrawal_requests.id"), nullable=True)
    
    entry_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # sale_credit | sale_reversal | return_shipping_charge | rto_shipping_charge | withdrawal_debit
    
    credit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal('0.00'), server_default="0.00")
    debit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal('0.00'), server_default="0.00")
    
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    # pending | cleared
    
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(50), nullable=True, default="system", server_default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
