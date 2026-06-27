import logging
import os
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.config import settings
from app.models.order import VendorOrder, VendorOrderItem
from app.models.return_ import VendorReturn

router = APIRouter()
logger = logging.getLogger(__name__)

class OrderLookupRequest(BaseModel):
    order_name: str = Field(..., description="Shopify order name, e.g. #1001")
    email: str = Field(..., description="Customer email address")

class ReturnItemSubmit(BaseModel):
    sku: str
    quantity: int
    reason: str
    return_type: str = "refund"  # "refund" or "replacement"
    damaged_photo_url: Optional[str] = None

class ReturnSubmitRequest(BaseModel):
    order_id: int
    items: List[ReturnItemSubmit]


@router.post("/lookup")
async def lookup_order(
    req: OrderLookupRequest,
    db: AsyncSession = Depends(get_db)
):
    name_queries = [req.order_name.strip()]
    if not req.order_name.startswith("#"):
        name_queries.append(f"#{req.order_name.strip()}")
    else:
        name_queries.append(req.order_name.strip()[1:])
        
    query = select(VendorOrder).where(
        VendorOrder.order_name.in_(name_queries),
        VendorOrder.customer_email.ilike(req.email.strip())
    )
    result = await db.execute(query)
    orders = result.scalars().all()
    
    if not orders:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found. Please check the order number and email address."
        )
        
    eligible_items = []
    
    for order in orders:
        if order.status == "cancelled":
            continue
            
        items_query = select(VendorOrderItem).where(VendorOrderItem.order_id == order.id)
        items_result = await db.execute(items_query)
        items = items_result.scalars().all()
        
        returns_query = select(VendorReturn).where(VendorReturn.order_id == order.id)
        returns_result = await db.execute(returns_query)
        existing_returns = returns_result.scalars().all()
        
        returned_qty_map = {}
        for r in existing_returns:
            if r.status == "rejected":
                continue
            returned_qty_map[r.sku] = returned_qty_map.get(r.sku, 0) + r.quantity
            
        for item in items:
            max_returnable = item.quantity - returned_qty_map.get(item.sku, 0)
            if max_returnable > 0:
                eligible_items.append({
                    "order_id": order.id,
                    "order_name": order.order_name,
                    "title": item.title,
                    "sku": item.sku,
                    "price": float(item.price),
                    "purchased_quantity": item.quantity,
                    "max_returnable_quantity": max_returnable
                })
                
    return {
        "order_name": req.order_name,
        "customer_email": req.email,
        "eligible_items": eligible_items
    }


@router.post("/submit")
async def submit_return(
    req: ReturnSubmitRequest,
    db: AsyncSession = Depends(get_db)
):
    order_result = await db.execute(select(VendorOrder).where(VendorOrder.id == req.order_id))
    order = order_result.scalars().first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found."
        )
        
    if not req.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No items selected for return."
        )
        
    created_returns = []
    
    for req_item in req.items:
        # Refund validation: photo is required
        if req_item.return_type == "refund" and not req_item.damaged_photo_url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Photo of damaged goods is required for refund requests."
            )
            
        if req_item.quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Return quantity must be greater than zero."
            )
            
        item_result = await db.execute(
            select(VendorOrderItem).where(
                VendorOrderItem.order_id == order.id,
                VendorOrderItem.sku == req_item.sku
            )
        )
        order_item = item_result.scalars().first()
        if not order_item:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Item with SKU {req_item.sku} does not belong to this order."
            )
            
        returns_result = await db.execute(
            select(VendorReturn).where(
                VendorReturn.order_id == order.id,
                VendorReturn.sku == req_item.sku
            )
        )
        existing_returns = returns_result.scalars().all()
        already_returned = sum(r.quantity for r in existing_returns if r.status != "rejected")
        
        if already_returned + req_item.quantity > order_item.quantity:
            max_allowed = order_item.quantity - already_returned
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot return {req_item.quantity} units of {order_item.title}. Only {max_allowed} units are eligible for return."
            )
            
        ret = VendorReturn(
            vendor_id=order.vendor_id,
            order_id=order.id,
            order_name=order.order_name,
            product_title=order_item.title,
            customer_name=order.customer_name,
            customer_email=order.customer_email,
            reason=req_item.reason,
            status="requested",
            sku=req_item.sku,
            quantity=req_item.quantity,
            refund_amount=order_item.price * req_item.quantity,
            return_type=req_item.return_type,
            damaged_photo_url=req_item.damaged_photo_url
        )
        db.add(ret)
        created_returns.append(ret)
        
    await db.commit()
    logger.info(f"Customer submitted return request for order ID {order.id}. Items created: {len(created_returns)}")
    return {"message": "Return request submitted successfully.", "count": len(created_returns)}


@router.post("/track")
async def track_order(
    req: OrderLookupRequest,
    db: AsyncSession = Depends(get_db)
):
    name_queries = [req.order_name.strip()]
    if not req.order_name.startswith("#"):
        name_queries.append(f"#{req.order_name.strip()}")
    else:
        name_queries.append(req.order_name.strip()[1:])
        
    query = select(VendorOrder).where(
        VendorOrder.order_name.in_(name_queries),
        VendorOrder.customer_email.ilike(req.email.strip())
    )
    result = await db.execute(query)
    orders = result.scalars().all()
    
    if not orders:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found. Please check the order number and email address."
        )
        
    order_details = []
    
    for order in orders:
        items_query = select(VendorOrderItem).where(VendorOrderItem.order_id == order.id)
        items_result = await db.execute(items_query)
        items = items_result.scalars().all()
        
        returns_query = select(VendorReturn).where(VendorReturn.order_id == order.id)
        returns_result = await db.execute(returns_query)
        existing_returns = returns_result.scalars().all()
        
        order_details.append({
            "order_id": order.id,
            "order_name": order.order_name,
            "status": order.status,
            "fulfillment_status": order.fulfillment_status or "unfulfilled",
            "financial_status": order.financial_status,
            "ordered_at": order.ordered_at.isoformat() if order.ordered_at else None,
            "forward_tracking": {
                "company": order.tracking_company,
                "number": order.tracking_number,
                "url": order.tracking_url
            },
            "items": [
                {
                    "title": item.title,
                    "sku": item.sku,
                    "quantity": item.quantity,
                    "price": float(item.price)
                } for item in items
            ],
            "returns": [
                {
                    "id": r.id,
                    "product_title": r.product_title,
                    "sku": r.sku,
                    "quantity": r.quantity,
                    "status": r.status,
                    "refund_amount": float(r.refund_amount) if r.refund_amount else 0.0,
                    "shiprocket_awb": r.shiprocket_awb,
                    "shiprocket_status": r.shiprocket_status,
                    "shiprocket_label_url": r.shiprocket_label_url,
                    "return_type": r.return_type,
                    "damaged_photo_url": r.damaged_photo_url
                } for r in existing_returns
            ]
        })
        
    return {
        "order_name": req.order_name,
        "customer_email": req.email,
        "orders": order_details
    }


@router.post("/upload")
async def upload_damaged_photo(
    file: UploadFile = File(...)
):
    # Validate it's an image
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image."
        )
    
    # Save the file
    os.makedirs(os.path.join(settings.UPLOAD_DIR, "returns"), exist_ok=True)
    filename = f"return_{datetime.utcnow().timestamp()}_{file.filename}"
    file_path = os.path.join(settings.UPLOAD_DIR, "returns", filename)
    
    with open(file_path, "wb") as f:
        f.write(await file.read())
        
    url = f"/{settings.UPLOAD_DIR}/returns/{filename}"
    return {"url": url}

