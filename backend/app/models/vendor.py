from __future__ import annotations
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base

class Vendor(Base):
    __tablename__ = "vendors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    shop_name: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    commission_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), default=Decimal("10.00"), server_default="10.00")
    business_details_complete: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    bank_details_complete: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=True)
    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    business_details: Mapped[VendorBusinessDetails | None] = relationship("VendorBusinessDetails", back_populates="vendor", uselist=False, cascade="all, delete-orphan")
    commission: Mapped[VendorCommission | None] = relationship("VendorCommission", back_populates="vendor", uselist=False, cascade="all, delete-orphan")

class VendorBusinessDetails(Base):
    __tablename__ = "vendor_business_details"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendors.id"), nullable=False, unique=True)
    business_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    business_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    gst_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pan_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    business_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    business_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    business_zip: Mapped[str | None] = mapped_column(String(20), nullable=True)
    business_country: Mapped[str | None] = mapped_column(String(100), nullable=True, default="India")
    pickup_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    pickup_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pickup_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pickup_zip: Mapped[str | None] = mapped_column(String(20), nullable=True)
    bank_account_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bank_account_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    bank_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bank_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bank_ifsc: Mapped[str | None] = mapped_column(String(20), nullable=True)
    bank_account_type: Mapped[str | None] = mapped_column(String(20), nullable=True, default="savings")
    upi_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=True)

    vendor: Mapped[Vendor] = relationship("Vendor", back_populates="business_details")

class VendorCommission(Base):
    __tablename__ = "vendor_commissions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(Integer, ForeignKey("vendors.id"), nullable=False, unique=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("10.00"))
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    vendor: Mapped[Vendor] = relationship("Vendor", back_populates="commission")
