import logging
from typing import Optional
from fastapi import APIRouter, Depends, Form, HTTPException, Response, Request
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.order import VendorOrder, VendorOrderItem
from app.models.product import VendorProduct
from app.services.call_service import MOCK_ACTIVE_CALLS

router = APIRouter()
logger = logging.getLogger(__name__)

class SimulatorResponse(BaseModel):
    call_sid: str
    digits: str

async def process_call_response(db: AsyncSession, shopify_order_id: str, digits: str) -> str:
    """
    Helper function to update order states and restore inventory if cancelled.
    """
    logger.info(f"Processing call response for order {shopify_order_id}. Digits: {digits}")
    
    # Fetch all orders associated with this Shopify order ID
    stmt = select(VendorOrder).where(VendorOrder.shopify_order_id == shopify_order_id)
    res = await db.execute(stmt)
    orders = res.scalars().all()
    
    if not orders:
        logger.warning(f"No orders found for Shopify order ID: {shopify_order_id}")
        return "Order not found"
        
    if digits == "1":
        # Confirm orders
        for o in orders:
            o.confirmation_status = "confirmed"
            db.add(o)
        await db.commit()
        logger.info(f"Orders for Shopify order {shopify_order_id} CONFIRMED.")
        return "confirmed"
        
    elif digits == "2":
        # Cancel orders
        for o in orders:
            o.confirmation_status = "cancelled"
            o.status = "cancelled"
            db.add(o)
            
            # Restore inventory stock levels
            items_stmt = select(VendorOrderItem).where(VendorOrderItem.order_id == o.id)
            items_res = await db.execute(items_stmt)
            items = items_res.scalars().all()
            
            for item in items:
                prod_stmt = select(VendorProduct).where(VendorProduct.sku == item.sku, VendorProduct.vendor_id == o.vendor_id)
                prod_res = await db.execute(prod_stmt)
                product = prod_res.scalars().first()
                if product:
                    product.quantity += item.quantity
                    db.add(product)
                    logger.info(f"Restored {item.quantity} units of SKU {item.sku} (Product ID {product.id})")
                    
        await db.commit()
        logger.info(f"Orders for Shopify order {shopify_order_id} CANCELLED. Inventory restored.")
        return "cancelled"
        
    else:
        # Invalid input
        for o in orders:
            o.confirmation_status = "failed"
            db.add(o)
        await db.commit()
        logger.warning(f"Invalid keypad digit {digits} for Shopify order {shopify_order_id}")
        return "failed"


@router.post("/twiml")
async def get_twiml(shopify_order_id: str):
    """
    Returns TwiML instructing Twilio to read confirmation text and gather keypress input.
    """
    twiml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Gather numDigits="1" action="/api/orders/confirm-call/callback?shopify_order_id={shopify_order_id}" method="POST" timeout="10">
        <Say voice="alice">Thanks for ordering from VMITR CART. To confirm your order, press 1. To cancel your order, press 2.</Say>
    </Gather>
    <Say voice="alice">We did not receive any input. Your order will remain pending. Goodbye.</Say>
</Response>
"""
    return Response(content=twiml_content, media_type="text/xml")


@router.post("/callback")
async def twilio_callback(
    shopify_order_id: str,
    Digits: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Handles Twilio's callback webhook containing DTMF digits.
    """
    logger.info(f"Received Twilio callback for order {shopify_order_id}. Digits: {Digits}")
    result = await process_call_response(db, shopify_order_id, Digits or "")
    
    # Return TwiML response to read back to the customer
    if result == "confirmed":
        message = "Thank you. Your order has been confirmed and is being processed."
    elif result == "cancelled":
        message = "Your order has been successfully cancelled. Thank you."
    else:
        message = "We did not receive valid input. Goodbye."
        
    twiml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="alice">{message}</Say>
    <Hangup/>
</Response>
"""
    return Response(content=twiml_response, media_type="text/xml")


@router.get("/simulator/active")
async def get_active_mock_calls():
    """
    Returns a list of active simulated calls.
    """
    return list(MOCK_ACTIVE_CALLS.values())


@router.post("/simulator/respond")
async def respond_mock_call(
    payload: SimulatorResponse,
    db: AsyncSession = Depends(get_db)
):
    """
    Allows the simulator UI to simulate DTMF keypad press responses.
    """
    call_sid = payload.call_sid
    digits = payload.digits
    
    if call_sid not in MOCK_ACTIVE_CALLS:
        raise HTTPException(status_code=404, detail="Active call not found or already completed.")
        
    call_info = MOCK_ACTIVE_CALLS[call_sid]
    shopify_order_id = call_info["shopify_order_id"]
    
    # Process order status changes and inventory restock
    result = await process_call_response(db, shopify_order_id, digits)
    
    # Remove from active mock calls
    MOCK_ACTIVE_CALLS.pop(call_sid, None)
    
    return {
        "status": "success",
        "result": result,
        "shopify_order_id": shopify_order_id
    }
