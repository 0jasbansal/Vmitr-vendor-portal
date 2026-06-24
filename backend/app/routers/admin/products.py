from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.product import VendorProduct
from app.models.admin import AdminUser
from app.services.auth_service import get_current_admin
from pydantic import BaseModel

router = APIRouter()

class ProductApprovalUpdate(BaseModel):
    approval_status: str  # approved, rejected, pending

@router.get("/")
async def list_products(
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    result = await db.execute(select(VendorProduct).order_by(VendorProduct.created_at.desc()))
    products = result.scalars().all()
    return products

@router.put("/{product_id}/approval")
async def update_product_approval(
    product_id: int,
    approval_update: ProductApprovalUpdate,
    db: AsyncSession = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    import json
    from app.models.vendor import Vendor
    from app.services.shopify_service import shopify_client
    from app.config import settings

    if approval_update.approval_status not in ("approved", "rejected", "pending"):
        raise HTTPException(status_code=400, detail="Invalid approval status")
        
    result = await db.execute(select(VendorProduct).where(VendorProduct.id == product_id))
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
        
    product.approval_status = approval_update.approval_status
    if approval_update.approval_status == "approved":
        product.status = "active"
        
        # Sync to Shopify
        vendor_res = await db.execute(select(Vendor).where(Vendor.id == product.vendor_id))
        vendor = vendor_res.scalars().first()
        vendor_name = vendor.shop_name if vendor else "VMITR Vendor"
        
        # Prepare Images
        shopify_images = []
        if product.images:
            try:
                img_urls = json.loads(product.images) if isinstance(product.images, str) else product.images
                for url in img_urls:
                    if url.startswith("http"):
                        shopify_images.append({"src": url})
                    else:
                        shopify_images.append({"src": f"{settings.PORTAL_URL.rstrip('/')}/{url.lstrip('/')}"})
            except Exception:
                pass

        if not product.shopify_product_id:
            # Create product in Shopify
            shopify_product_payload = {
                "title": product.title,
                "body_html": product.description or "",
                "vendor": vendor_name,
                "product_type": product.product_type or product.category or "",
                "status": "active",
                "tags": product.tags or "",
                "images": shopify_images,
                "variants": [
                    {
                        "price": str(product.price),
                        "compare_at_price": str(product.compare_at_price) if product.compare_at_price else None,
                        "sku": product.sku or f"vmitr-{product.id}",
                        "inventory_management": "shopify",
                        "inventory_quantity": product.quantity
                    }
                ]
            }
            res = await shopify_client.create_product(shopify_product_payload)
            if res and "product" in res:
                shopify_prod = res["product"]
                product.shopify_product_id = str(shopify_prod["id"])
                if shopify_prod.get("variants"):
                    product.shopify_variant_id = str(shopify_prod["variants"][0]["id"])
        else:
            # Update product status to active in Shopify
            shopify_product_payload = {
                "status": "active",
                "images": shopify_images
            }
            await shopify_client.update_product(product.shopify_product_id, shopify_product_payload)
            
            # Sync quantity using Inventory API
            if product.shopify_variant_id:
                await shopify_client.update_inventory(product.shopify_variant_id, product.quantity)
    
    elif approval_update.approval_status in ("rejected", "pending"):
        # If rejected/pending and already synced to Shopify, set status to draft
        if product.shopify_product_id:
            await shopify_client.update_product(product.shopify_product_id, {"status": "draft"})
        
    await db.commit()
    await db.refresh(product)
    
    return {"message": "Product approval status updated", "product": product}
