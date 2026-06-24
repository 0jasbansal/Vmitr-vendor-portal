from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.vendor import Vendor
from app.models.admin import AdminUser
from app.services.auth_service import get_current_admin
from pydantic import BaseModel

router = APIRouter()

class VendorStatusUpdate(BaseModel):
    is_active: bool
    is_approved: bool

@router.get("/")
async def list_vendors(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    result = await db.execute(select(Vendor).order_by(Vendor.created_at.desc()))
    vendors = result.scalars().all()
    
    out = []
    for v in vendors:
        is_approved = v.status in ("approved", "suspended")
        is_active = v.status == "approved"
        out.append({
            "id": v.id,
            "email": v.email,
            "shop_name": v.shop_name,
            "owner_name": v.owner_name,
            "phone": v.phone,
            "status": v.status,
            "is_approved": is_approved,
            "is_active": is_active,
            "created_at": v.created_at.isoformat() if v.created_at else None
        })
    return out

@router.put("/{vendor_id}/status")
async def update_vendor_status(
    vendor_id: int,
    status_update: VendorStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    result = await db.execute(select(Vendor).where(Vendor.id == vendor_id))
    vendor = result.scalars().first()
    
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
        
    if status_update.is_approved:
        if status_update.is_active:
            vendor.status = "approved"
        else:
            vendor.status = "suspended"
    else:
        vendor.status = "rejected"
        
    await db.commit()
    await db.refresh(vendor)
    
    is_approved = vendor.status in ("approved", "suspended")
    is_active = vendor.status == "approved"
    
    return {
        "message": "Vendor status updated successfully",
        "vendor": {
            "id": vendor.id,
            "email": vendor.email,
            "shop_name": vendor.shop_name,
            "owner_name": vendor.owner_name,
            "phone": vendor.phone,
            "status": vendor.status,
            "is_approved": is_approved,
            "is_active": is_active
        }
    }
