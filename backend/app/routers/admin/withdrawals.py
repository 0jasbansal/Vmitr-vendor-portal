from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.withdrawal import WithdrawalRequest
from app.models.admin import AdminUser
from app.services.auth_service import get_current_admin
from pydantic import BaseModel

router = APIRouter()

class WithdrawalStatusUpdate(BaseModel):
    status: str  # approved, rejected
    admin_notes: Optional[str] = None
    transaction_ref: Optional[str] = None

@router.get("/")
async def list_withdrawals(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    result = await db.execute(select(WithdrawalRequest).order_by(WithdrawalRequest.created_at.desc()))
    withdrawals = result.scalars().all()
    return withdrawals

@router.put("/{withdrawal_id}/status")
async def update_withdrawal_status(
    withdrawal_id: int,
    status_update: WithdrawalStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    if status_update.status not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid status")
        
    result = await db.execute(select(WithdrawalRequest).where(WithdrawalRequest.id == withdrawal_id))
    req = result.scalars().first()
    
    if not req:
        raise HTTPException(status_code=404, detail="Withdrawal request not found")
        
    if status_update.status == "approved" and req.status != "approved":
        from decimal import Decimal
        from app.services import ledger_service
        await ledger_service.post_ledger_entry(
            db=db,
            vendor_id=req.vendor_id,
            entry_type="withdrawal_debit",
            credit=Decimal('0.00'),
            debit=req.amount,
            status="cleared",
            description=f"Withdrawal request approved (Ref: {status_update.transaction_ref or 'N/A'})",
            withdrawal_id=req.id,
            created_by=f"admin:{current_admin.username}"
        )

    req.status = status_update.status
    req.admin_notes = status_update.admin_notes
    req.transaction_ref = status_update.transaction_ref
    req.processed_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(req)
    
    return {"message": f"Withdrawal request {status_update.status}", "request": req}
