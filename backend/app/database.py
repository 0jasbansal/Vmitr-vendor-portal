from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.config import settings
import logging
from sqlalchemy import text

logger = logging.getLogger(__name__)

engine = create_async_engine(settings.DATABASE_URL, echo=False, future=True)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db():
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()

async def verify_and_update_schema():
    commands = [
        ("vendor_products", "shopify_product_id", "VARCHAR(50) NULL"),
        ("vendor_products", "shopify_variant_id", "VARCHAR(50) NULL"),
        ("product_variants", "shopify_variant_id", "VARCHAR(50) NULL"),
        ("vendor_orders", "shopify_order_id", "VARCHAR(50) NULL"),
        ("vendor_order_items", "shopify_line_item_id", "VARCHAR(50) NULL"),
        # Extensions for Shiprocket Return tracking
        ("vendor_returns", "product_id", "INTEGER NULL"),
        ("vendor_returns", "sku", "VARCHAR(100) NULL"),
        ("vendor_returns", "quantity", "INTEGER DEFAULT 1"),
        ("vendor_returns", "shiprocket_order_id", "VARCHAR(50) NULL"),
        ("vendor_returns", "shiprocket_shipment_id", "VARCHAR(50) NULL"),
        ("vendor_returns", "shiprocket_awb", "VARCHAR(50) NULL"),
        ("vendor_returns", "shiprocket_label_url", "TEXT NULL"),
        ("vendor_returns", "shiprocket_status", "VARCHAR(50) NULL"),
        # B2B order fields
        ("vendor_orders", "buyer_company", "VARCHAR(255) NULL"),
        ("vendor_orders", "buyer_gstin", "VARCHAR(50) NULL"),
        # Return replacement and photo validation fields
        ("vendor_returns", "return_type", "VARCHAR(50) DEFAULT 'refund'"),
        ("vendor_returns", "damaged_photo_url", "TEXT NULL"),
        # Order confirmation call fields
        ("vendor_orders", "confirmation_status", "VARCHAR(50) DEFAULT 'pending_call'"),
        ("vendor_orders", "confirmation_call_sid", "VARCHAR(100) NULL"),
        # Dropship reseller fields
        ("vendor_orders", "is_dropship", "BOOLEAN DEFAULT FALSE"),
        ("vendor_orders", "reseller_id", "INTEGER NULL"),
    ]
    async with engine.begin() as conn:
        for table, column, col_type in commands:
            try:
                await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}"))
                logger.info(f"Added column {column} to table {table}")
            except Exception as e:
                logger.debug(f"Column {column} in {table} check/alter: {e}")

