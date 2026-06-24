from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.vendor import Vendor
from app.models.product import VendorProduct
from app.models.order import VendorOrderItem
from app.models.withdrawal import WithdrawalRequest
from app.models.admin import AdminUser
from app.services.auth_service import get_current_admin

router = APIRouter()

@router.get("/stats")
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    # Total Vendors
    vendors_result = await db.execute(select(func.count(Vendor.id)))
    total_vendors = vendors_result.scalar() or 0

    # Total Products
    products_result = await db.execute(select(func.count(VendorProduct.id)))
    total_products = products_result.scalar() or 0

    # Total Sales (from VendorOrderItems)
    sales_result = await db.execute(select(func.sum(VendorOrderItem.total_price)))
    total_sales = sales_result.scalar() or 0.0

    # Pending Withdrawals
    withdrawals_result = await db.execute(select(func.count(WithdrawalRequest.id)).where(WithdrawalRequest.status == "pending"))
    pending_withdrawals = withdrawals_result.scalar() or 0

    return {
        "total_vendors": total_vendors,
        "total_products": total_products,
        "total_sales": float(total_sales),
        "pending_withdrawals": pending_withdrawals
    }
