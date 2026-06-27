from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import engine
from app.middleware.security import SecurityHeadersMiddleware
from app.routers.vendor import auth as vendor_auth
from app.routers.vendor import profile as vendor_profile
from app.routers.vendor import products as vendor_products
from app.routers.vendor import orders as vendor_orders
from app.routers.vendor import dashboard as vendor_dashboard
from app.routers.vendor import notifications as vendor_notifications
from app.routers.vendor import coupons as vendor_coupons
from app.routers.vendor import payouts as vendor_payouts
from app.routers.vendor import returns_ as vendor_returns
from app.routers.vendor import support as vendor_support
from app.routers.vendor import withdrawals as vendor_withdrawals
from app.routers.vendor import dropship as vendor_dropship
from app.routers.admin import auth as admin_auth
from app.routers.admin import dashboard as admin_dashboard
from app.routers.admin import vendors as admin_vendors
from app.routers.admin import products as admin_products
from app.routers.admin import withdrawals as admin_withdrawals
from app.routers.admin import settings as admin_settings
from app.routers import customer_returns as customer_returns_router
from app.routers import order_confirmation as order_confirmation_router
from app.routers import shopify as shopify_router

app = FastAPI(
    title="Vendor Portal API",
    description="Backend API for Shopify Vendor Portal",
    version="1.0.0",
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import os
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount(f"/{settings.UPLOAD_DIR}", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(vendor_auth.router, prefix="/api/vendor/auth", tags=["Vendor Auth"])
app.include_router(vendor_profile.router, prefix="/api/vendor/profile", tags=["Vendor Profile"])
app.include_router(vendor_products.router, prefix="/api/vendor/products", tags=["Vendor Products"])
app.include_router(vendor_orders.router, prefix="/api/vendor/orders", tags=["Vendor Orders"])
app.include_router(vendor_dashboard.router, prefix="/api/vendor/dashboard", tags=["Vendor Dashboard"])
app.include_router(vendor_notifications.router, prefix="/api/vendor/notifications", tags=["Vendor Notifications"])
app.include_router(vendor_coupons.router, prefix="/api/vendor/coupons", tags=["Vendor Coupons"])
app.include_router(vendor_payouts.router, prefix="/api/vendor/payouts", tags=["Vendor Payouts"])
app.include_router(vendor_returns.router, prefix="/api/vendor/returns", tags=["Vendor Returns"])
app.include_router(vendor_support.router, prefix="/api/vendor/support", tags=["Vendor Support"])
app.include_router(vendor_withdrawals.router, prefix="/api/vendor/withdrawals", tags=["Vendor Withdrawals"])
app.include_router(vendor_dropship.router, prefix="/api/vendor/dropship", tags=["Vendor Dropship"])
app.include_router(admin_auth.router, prefix="/api/admin/auth", tags=["Admin Auth"])
app.include_router(admin_dashboard.router, prefix="/api/admin/dashboard", tags=["Admin Dashboard"])
app.include_router(admin_vendors.router, prefix="/api/admin/vendors", tags=["Admin Vendors"])
app.include_router(admin_products.router, prefix="/api/admin/products", tags=["Admin Products"])
app.include_router(admin_withdrawals.router, prefix="/api/admin/withdrawals", tags=["Admin Withdrawals"])
app.include_router(admin_settings.router, prefix="/api/admin/settings", tags=["Admin Settings"])
app.include_router(shopify_router.router, prefix="/api/shopify", tags=["Shopify Integration"])
app.include_router(customer_returns_router.router, prefix="/api/customer/returns", tags=["Customer Returns"])
app.include_router(order_confirmation_router.router, prefix="/api/orders/confirm-call", tags=["Order Confirmation Call"])


import pathlib
FRONTEND_DIR = pathlib.Path(__file__).resolve().parent.parent.parent
SELLER_FRONTEND_DIR = FRONTEND_DIR.parent / "seller-portal"

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": "1.0.0"}

import os
os.makedirs(SELLER_FRONTEND_DIR, exist_ok=True)
app.mount("/seller", StaticFiles(directory=str(SELLER_FRONTEND_DIR), html=True), name="seller")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


async def start_ledger_sweep_loop():
    import asyncio
    import logging
    from app.database import async_session_maker
    from app.services.ledger_service import sweep_pending_to_cleared
    
    logger = logging.getLogger(__name__)
    logger.info("Starting background ledger sweep loop...")
    
    while True:
        try:
            async with async_session_maker() as session:
                await sweep_pending_to_cleared(session)
        except Exception as e:
            logger.error(f"Error during background ledger sweep: {e}")
        # Run every 24 hours (86400 seconds)
        await asyncio.sleep(86400)


@app.on_event("startup")
async def startup_event():
    from app.database import verify_and_update_schema, engine
    from app.models.base import Base
    import app.models # ensure all models are registered
    import asyncio
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    await verify_and_update_schema()
    
    # Start the background sweep task
    asyncio.create_task(start_ledger_sweep_loop())


@app.on_event("shutdown")
async def shutdown_event():
    await engine.dispose()
