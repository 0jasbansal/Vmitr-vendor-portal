import asyncio
from decimal import Decimal
from sqlalchemy import select
from passlib.hash import bcrypt
from app.database import async_session_maker
from app.models.admin import AdminUser
from app.models.settings import PlatformSetting
from app.models.category import ProductCategory
from app.models.vendor import Vendor, VendorBusinessDetails
from app.models.product import VendorProduct
from app.models.order import VendorOrder, VendorOrderItem


async def seed_db():
    async with async_session_maker() as db:
        admin_result = await db.execute(select(AdminUser).where(AdminUser.username == "admin"))
        if not admin_result.scalars().first():
            print("Seeding admin user...")
            admin = AdminUser(
                username="admin",
                password_hash=bcrypt.hash("admin123"),
                display_name="Administrator"
            )
            db.add(admin)

        vendor_result = await db.execute(select(Vendor).where(Vendor.email == "vendor@example.com"))
        if not vendor_result.scalars().first():
            print("Seeding default vendor user...")
            vendor = Vendor(
                email="vendor@example.com",
                password_hash=bcrypt.hash("vendor123"),
                shop_name="Example Shop",
                owner_name="John Doe",
                phone="1234567890",
                status="approved",
                business_details_complete=True,
                bank_details_complete=True,
            )
            db.add(vendor)
            await db.flush()
            
            biz_details = VendorBusinessDetails(
                vendor_id=vendor.id,
                business_name="Example Business",
                business_type="retail",
                gst_number="22AAAAA0000A1Z5",
                pan_number="ABCDE1234F",
                business_address="123 Street",
                business_city="Mumbai",
                business_state="Maharashtra",
                business_zip="400001",
                business_country="India"
            )
            db.add(biz_details)

        # Seeding default products for the vendor
        vendor_result = await db.execute(select(Vendor).where(Vendor.email == "vendor@example.com"))
        vendor = vendor_result.scalars().first()
        if vendor:
            product_result = await db.execute(select(VendorProduct).where(VendorProduct.vendor_id == vendor.id))
            if not product_result.scalars().first():
                print("Seeding default products for the vendor...")
                products = [
                    VendorProduct(
                        vendor_id=vendor.id,
                        title="Premium Wireless Headphones",
                        description="Experience high-quality sound with these noise-canceling wireless headphones.",
                        price=Decimal("4999.00"),
                        compare_at_price=Decimal("6999.00"),
                        sku="HEADPHONE-001",
                        quantity=50,
                        product_type="Electronics",
                        brand="SoundMaster",
                        category="Electronics",
                        status="active",
                        approval_status="approved",
                        is_featured=True
                    ),
                    VendorProduct(
                        vendor_id=vendor.id,
                        title="Minimalist Leather Wallet",
                        description="A sleek and durable leather wallet with multiple card slots.",
                        price=Decimal("1299.00"),
                        compare_at_price=Decimal("1999.00"),
                        sku="WALLET-002",
                        quantity=100,
                        product_type="Fashion",
                        brand="LeatherCraft",
                        category="Clothing & Fashion",
                        status="active",
                        approval_status="approved",
                        is_featured=False
                    ),
                    VendorProduct(
                        vendor_id=vendor.id,
                        title="Smart Fitness Band",
                        description="Track your daily activity, heart rate, and sleep with this sleek smart band.",
                        price=Decimal("2499.00"),
                        compare_at_price=Decimal("3499.00"),
                        sku="BAND-003",
                        quantity=30,
                        product_type="Electronics",
                        brand="FitTech",
                        category="Electronics",
                        status="active",
                        approval_status="approved",
                        is_featured=True
                    )
                ]
                for p in products:
                    db.add(p)

        # Seeding default orders for the vendor
        order_result = await db.execute(select(VendorOrder).where(VendorOrder.vendor_id == vendor.id))
        if not order_result.scalars().first():
            print("Seeding default orders for the vendor...")
            # 1. Prepaid Order
            o1 = VendorOrder(
                vendor_id=vendor.id,
                order_name="#1001",
                customer_name="Alice Smith",
                customer_email="alice@example.com",
                customer_phone="9876543210",
                shipping_name="Alice Smith",
                shipping_address1="Flat 402, Green Glen Layout",
                shipping_city="Bengaluru",
                shipping_province="Karnataka",
                shipping_zip="560103",
                shipping_country="India",
                shipping_phone="9876543210",
                subtotal_price=Decimal("4999.00"),
                shipping_price=Decimal("100.00"),
                total_price=Decimal("5099.00"),
                financial_status="paid",
                status="processing"
            )
            db.add(o1)
            await db.flush()
            
            i1 = VendorOrderItem(
                order_id=o1.id,
                title="Premium Wireless Headphones",
                sku="HEADPHONE-001",
                quantity=1,
                price=Decimal("4999.00"),
                total_price=Decimal("4999.00")
            )
            db.add(i1)

            # 2. Pending COD Order
            o2 = VendorOrder(
                vendor_id=vendor.id,
                order_name="#1002",
                customer_name="Bob Johnson",
                customer_email="bob@example.com",
                customer_phone="9123456789",
                shipping_name="Bob Johnson",
                shipping_address1="House 12, Sector 5",
                shipping_city="Gurugram",
                shipping_province="Haryana",
                shipping_zip="122001",
                shipping_country="India",
                shipping_phone="9123456789",
                subtotal_price=Decimal("1299.00"),
                shipping_price=Decimal("0.00"),
                total_price=Decimal("1299.00"),
                financial_status="pending",
                status="pending"
            )
            db.add(o2)
            await db.flush()
            
            i2 = VendorOrderItem(
                order_id=o2.id,
                title="Minimalist Leather Wallet",
                sku="WALLET-002",
                quantity=1,
                price=Decimal("1299.00"),
                total_price=Decimal("1299.00")
            )
            db.add(i2)

            # 3. Shipped COD Order
            o3 = VendorOrder(
                vendor_id=vendor.id,
                order_name="#1003",
                customer_name="Charlie Brown",
                customer_email="charlie@example.com",
                customer_phone="9988776655",
                shipping_name="Charlie Brown",
                shipping_address1="Flat 3C, Sky Heights",
                shipping_city="Mumbai",
                shipping_province="Maharashtra",
                shipping_zip="400011",
                shipping_country="India",
                shipping_phone="9988776655",
                subtotal_price=Decimal("2499.00"),
                shipping_price=Decimal("0.00"),
                total_price=Decimal("2499.00"),
                financial_status="pending",
                status="shipped",
                tracking_company="Delhivery",
                tracking_number="DEL123456789"
            )
            db.add(o3)
            await db.flush()
            
            i3 = VendorOrderItem(
                order_id=o3.id,
                title="Smart Fitness Band",
                sku="BAND-003",
                quantity=1,
                price=Decimal("2499.00"),
                total_price=Decimal("2499.00")
            )
            db.add(i3)

        settings_result = await db.execute(select(PlatformSetting))
        existing_settings = {s.key: s.value for s in settings_result.scalars().all()}

        default_settings = {
            "default_commission": "10",
            "min_withdrawal_amount": "500",
            "withdrawal_fee": "0",
            "currency": "INR",
            "currency_symbol": "\u20b9",
            "tax_enabled": "1",
            "gst_enabled": "1",
            "product_approval_required": "0",
            "auto_approve_vendors": "0",
            "max_images_per_product": "10",
            "max_variants_per_product": "50",
        }
        for key, value in default_settings.items():
            if key not in existing_settings:
                print(f"Seeding setting: {key}")
                db.add(PlatformSetting(key=key, value=value))

        cat_result = await db.execute(select(ProductCategory))
        if not cat_result.scalars().first():
            print("Seeding categories...")
            categories = [
                "Electronics", "Clothing & Fashion", "Home & Kitchen",
                "Beauty & Personal Care", "Books & Stationery", "Sports & Fitness",
                "Toys & Games", "Food & Beverages", "Health & Wellness", "Automotive"
            ]
            for idx, cat_name in enumerate(categories):
                slug = cat_name.lower().replace(" & ", "-").replace(" ", "-")
                db.add(ProductCategory(
                    name=cat_name, slug=slug, sort_order=idx, commission_rate=Decimal("10.00")
                ))

        await db.commit()
        print("Database seeding completed.")


if __name__ == "__main__":
    asyncio.run(seed_db())
