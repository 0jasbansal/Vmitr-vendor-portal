import logging
import json
import hmac
import hashlib
import base64
import os
import httpx
from decimal import Decimal
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Header, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.config import settings
from app.models.product import VendorProduct
from app.models.order import VendorOrder, VendorOrderItem
from app.services.call_service import call_service

router = APIRouter()
logger = logging.getLogger(__name__)

def update_env_file(key: str, value: str):
    # Resolve backend path and check parent levels for .env
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Try 3 levels up (vendor-portal root)
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
    env_path = os.path.join(root_dir, ".env")
    
    # Fallback to 2 levels up (backend root)
    if not os.path.exists(env_path):
        backend_dir = os.path.dirname(os.path.dirname(current_dir))
        env_path = os.path.join(backend_dir, ".env")
        
    # Second fallback to current working directory
    if not os.path.exists(env_path):
        env_path = os.path.abspath(".env")
        
    if not os.path.exists(env_path):
        logger.error(f".env file not found. Checked options up to {env_path}")
        return False
        
    with open(env_path, "r") as f:
        lines = f.readlines()
        
    updated = False
    for i, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[i] = f"{key}={value}\n"
            updated = True
            break
            
    if not updated:
        lines.append(f"{key}={value}\n")
        
    with open(env_path, "w") as f:
        f.writelines(lines)
    logger.info(f"Updated {key} in .env file at {env_path}")
    return True


# --- ONE-CLICK SETUP OAUTH FLOW ---

@router.get("/login")
async def shopify_login(shop: str):
    if not shop:
        raise HTTPException(status_code=400, detail="Missing shop parameter. Usage: /api/shopify/login?shop=your-store.myshopify.com")
        
    if not shop.endswith(".myshopify.com"):
        shop = f"{shop}.myshopify.com"
        
    client_id = settings.SHOPIFY_API_KEY
    scopes = "write_products,read_products,write_orders,read_orders,write_inventory,read_inventory,read_locations"
    # Dynamic callback URL
    redirect_uri = f"{settings.PORTAL_URL.rstrip('/')}/api/shopify/oauth/callback"
    
    authorize_url = f"https://{shop}/admin/oauth/authorize?client_id={client_id}&scope={scopes}&redirect_uri={redirect_uri}"
    logger.info(f"Initiating Shopify OAuth login redirecting to: {authorize_url}")
    return RedirectResponse(url=authorize_url)

@router.get("/oauth/callback", response_class=HTMLResponse)
async def shopify_oauth_callback(code: str, shop: str):
    client_id = settings.SHOPIFY_API_KEY
    # The Client Secret is stored in SHOPIFY_WEBHOOK_SECRET. If empty or overwritten, fallback to SHOPIFY_API_PASSWORD.
    client_secret = settings.SHOPIFY_WEBHOOK_SECRET
    if not client_secret or client_secret.startswith("shpat_"):
        client_secret = settings.SHOPIFY_API_PASSWORD
    
    token_url = f"https://{shop}/admin/oauth/access_token"
    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code
    }
    
    async with httpx.AsyncClient() as client:
        try:
            res = await client.post(token_url, json=payload)
            res.raise_for_status()
            token_data = res.json()
            access_token = token_data.get("access_token")
            
            if not access_token:
                return "<h3>Error: No access token was returned by Shopify. Please check your app credentials.</h3>"
                
            # Write access token directly into .env
            update_env_file("SHOPIFY_API_PASSWORD", access_token)
            settings.SHOPIFY_API_PASSWORD = access_token
            
            return f"""
            <html>
                <head>
                    <title>Setup Successful</title>
                    <style>
                        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; text-align: center; padding: 50px; background: #f3f4f6; color: #1f2937; }}
                        .card {{ background: white; padding: 40px; border-radius: 12px; display: inline-block; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1); max-width: 500px; }}
                        h1 {{ color: #10b981; }}
                        p {{ font-size: 16px; line-height: 1.5; color: #4b5563; }}
                        .code {{ background: #f3f4f6; padding: 10px; border-radius: 6px; font-family: monospace; word-break: break-all; margin-top: 10px; }}
                    </style>
                </head>
                <body>
                    <div class="card">
                        <h1>✓ Shopify Sync Connected!</h1>
                        <p>The Admin API Access Token has been successfully generated and saved directly to your <strong>.env</strong> file.</p>
                        <p><strong>Access Token Saved:</strong></p>
                        <div class="code">{access_token}</div>
                        <p style="margin-top:20px; font-weight:600;">You can close this tab now. Please restart your uvicorn server to apply the changes!</p>
                    </div>
                </body>
            </html>
            """
        except Exception as e:
            logger.error(f"Failed to exchange OAuth code for access token: {e}")
            detail_msg = ""
            if hasattr(e, 'response') and e.response:
                detail_msg = f" Response: {e.response.text}"
            return f"<h3>Error: Failed to obtain access token from Shopify.{detail_msg}</h3>"

# --- ORDER WEBHOOK ---

@router.post("/webhooks/orders/create")
async def shopify_order_created_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    x_shopify_hmac_sha256: str = Header(None)
):
    body = await request.body()
    
    # Signature Verification
    webhook_secret = settings.SHOPIFY_WEBHOOK_SECRET or settings.SHOPIFY_API_PASSWORD
    if webhook_secret and x_shopify_hmac_sha256:
        hash_code = hmac.new(webhook_secret.encode('utf-8'), body, hashlib.sha256).digest()
        computed_hmac = base64.b64encode(hash_code).decode('utf-8')
        if not hmac.compare_digest(computed_hmac, x_shopify_hmac_sha256):
            logger.error("Shopify webhook verification failed! Signatures do not match.")
            raise HTTPException(status_code=401, detail="Webhook signature verification failed")
    elif not x_shopify_hmac_sha256:
        logger.warning("Shopify webhook received without signature header. Proceeding without verification.")
            
    try:
        order_data = json.loads(body.decode('utf-8'))
    except Exception as e:
        logger.error(f"Failed to parse Shopify webhook body: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON")
        
    shopify_order_id = str(order_data.get("id"))
    order_name = order_data.get("name", f"Shopify Order {shopify_order_id}")
    
    logger.info(f"Processing Shopify order webhook: ID={shopify_order_id}, Name={order_name}")
    
    line_items = order_data.get("line_items", [])
    if not line_items:
        return {"status": "ignored", "message": "No line items in order"}
        
    vendor_items = {} # vendor_id -> list of (line_item, db_product)
    
    for item in line_items:
        shopify_prod_id = str(item.get("product_id"))
        result = await db.execute(select(VendorProduct).where(VendorProduct.shopify_product_id == shopify_prod_id))
        product = result.scalars().first()
        
        if product:
            vendor_id = product.vendor_id
            if vendor_id not in vendor_items:
                vendor_items[vendor_id] = []
            vendor_items[vendor_id].append((item, product))
        else:
            logger.warning(f"Could not map Shopify product {shopify_prod_id} to a vendor portal product.")
            
    if not vendor_items:
        return {"status": "ignored", "message": "None of the products belong to vendors in this portal"}
        
    created_orders = []
    for vendor_id, items_and_products in vendor_items.items():
        exists_res = await db.execute(
            select(VendorOrder).where(
                VendorOrder.shopify_order_id == shopify_order_id,
                VendorOrder.vendor_id == vendor_id
            )
        )
        existing_order = exists_res.scalars().first()
        if existing_order:
            logger.info(f"Order {shopify_order_id} for vendor {vendor_id} already exists. Skipping.")
            continue
            
        customer = order_data.get("customer", {}) or {}
        customer_name = f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip() or "Guest Customer"
        customer_email = customer.get("email")
        customer_phone = customer.get("phone")
        
        shipping = order_data.get("shipping_address", {}) or {}
        shipping_name = shipping.get("name") or f"{shipping.get('first_name', '')} {shipping.get('last_name', '')}".strip()
        shipping_address1 = shipping.get("address1")
        shipping_address2 = shipping.get("address2")
        shipping_city = shipping.get("city")
        shipping_province = shipping.get("province")
        shipping_zip = shipping.get("zip")
        shipping_country = shipping.get("country")
        shipping_phone = shipping.get("phone")
        
        # B2B buyer extraction
        buyer_company = shipping.get("company") or (order_data.get("billing_address", {}) or {}).get("company")
        buyer_gstin = None
        note_attributes = order_data.get("note_attributes", []) or []
        for attr in note_attributes:
            if isinstance(attr, dict) and attr.get("name", "").upper() in ("GSTIN", "GST", "GST ID", "TAX ID", "TAX REGISTRATION NUMBER", "BUSINESS TAX ID"):
                buyer_gstin = attr.get("value")
                break
        
        financial_status = order_data.get("financial_status", "pending")
        fulfillment_status = order_data.get("fulfillment_status") or "unfulfilled"
        
        ordered_at_str = order_data.get("created_at")
        ordered_at = datetime.utcnow()
        if ordered_at_str:
            try:
                ordered_at = datetime.fromisoformat(ordered_at_str.replace("Z", "+00:00"))
            except Exception:
                pass
                
        vendor_subtotal = Decimal("0.00")
        for item, _ in items_and_products:
            price = Decimal(str(item.get("price", "0.00")))
            qty = int(item.get("quantity", 1))
            vendor_subtotal += price * qty
            
        vendor_order = VendorOrder(
            vendor_id=vendor_id,
            order_name=order_name,
            shopify_order_id=shopify_order_id,
            customer_name=customer_name,
            customer_email=customer_email,
            customer_phone=customer_phone,
            shipping_name=shipping_name,
            shipping_address1=shipping_address1,
            shipping_address2=shipping_address2,
            shipping_city=shipping_city,
            shipping_province=shipping_province,
            shipping_zip=shipping_zip,
            shipping_country=shipping_country,
            shipping_phone=shipping_phone,
            buyer_company=buyer_company,
            buyer_gstin=buyer_gstin,
            subtotal_price=vendor_subtotal,
            total_price=vendor_subtotal,
            financial_status=financial_status,
            fulfillment_status=fulfillment_status,
            status="pending",
            ordered_at=ordered_at
        )
        db.add(vendor_order)
        await db.flush()
        
        for item, product in items_and_products:
            price = Decimal(str(item.get("price", "0.00")))
            qty = int(item.get("quantity", 1))
            shopify_item_id = str(item.get("id"))
            
            order_item = VendorOrderItem(
                order_id=vendor_order.id,
                title=item.get("name", product.title),
                sku=item.get("sku", product.sku),
                quantity=qty,
                price=price,
                total_price=price * qty,
                shopify_line_item_id=shopify_item_id
            )
            db.add(order_item)
            
            product.quantity = max(0, product.quantity - qty)
            
        created_orders.append(vendor_id)
        
    await db.commit()
    
    # Trigger confirmation call if a phone number exists
    customer = order_data.get("customer", {}) or {}
    shipping = order_data.get("shipping_address", {}) or {}
    customer_phone = customer.get("phone") or shipping.get("phone") or (order_data.get("billing_address", {}) or {}).get("phone")
    customer_name = f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip() or "Guest Customer"
    
    if customer_phone:
        background_tasks.add_task(call_service.trigger_confirmation_call, db, shopify_order_id, customer_phone, customer_name)
    else:
        logger.warning(f"No phone number found for order {shopify_order_id}. Automatic confirmation call skipped.")

    logger.info(f"Successfully processed order {shopify_order_id}. Split created for vendor IDs: {created_orders}")
    return {"status": "success", "synced_vendors": created_orders}

@router.get("/health")
async def shopify_health_check():
    store = settings.SHOPIFY_STORE
    token = settings.SHOPIFY_API_PASSWORD
    if not token or not store:
        return {"status": "error", "detail": "Shopify API credentials not configured in settings"}
    
    url = f"https://{store}/admin/api/{settings.SHOPIFY_API_VERSION}/shop.json"
    headers = {"X-Shopify-Access-Token": token}

    
    async with httpx.AsyncClient() as client:
        try:
            res = await client.get(url, headers=headers)
            if res.status_code == 200:
                data = res.json().get("shop", {})
                return {
                    "status": "connected",
                    "shop_name": data.get("name"),
                    "domain": data.get("domain"),
                    "myshopify_domain": data.get("myshopify_domain"),
                    "email": data.get("email"),
                    "currency": data.get("currency")
                }
            else:
                return {"status": "error", "code": res.status_code, "detail": res.text}
        except Exception as e:
            return {"status": "error", "detail": str(e)}

