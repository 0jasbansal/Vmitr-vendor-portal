import logging
from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy import select, func, update, over
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.ledger import VendorLedger

logger = logging.getLogger(__name__)

async def post_ledger_entry(
    db: AsyncSession,
    vendor_id: int,
    entry_type: str,
    credit: Decimal = Decimal('0.00'),
    debit: Decimal = Decimal('0.00'),
    status: str = "cleared",
    description: str = None,
    order_id: int = None,
    return_id: int = None,
    withdrawal_id: int = None,
    created_by: str = "system"
) -> VendorLedger:
    """Posts a new ledger entry to the running vendor ledger."""
    entry = VendorLedger(
        vendor_id=vendor_id,
        entry_type=entry_type,
        credit_amount=credit,
        debit_amount=debit,
        status=status,
        description=description,
        order_id=order_id,
        return_id=return_id,
        withdrawal_id=withdrawal_id,
        created_by=created_by
    )
    db.add(entry)
    await db.flush()
    logger.info(
        f"Posted ledger entry: type={entry_type}, vendor={vendor_id}, "
        f"credit={credit}, debit={debit}, status={status}"
    )
    return entry

async def get_ledger_entries_with_balance(db: AsyncSession, vendor_id: int):
    """
    Returns ledger entries with dynamically computed running balance 
    using a SQL window function partitioned by vendor.
    """
    running_bal = func.sum(VendorLedger.credit_amount - VendorLedger.debit_amount).over(
        partition_by=VendorLedger.vendor_id,
        order_by=[VendorLedger.created_at, VendorLedger.id],
        rows=(None, 0) # ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ).label("running_balance")
    
    stmt = select(
        VendorLedger,
        running_bal
    ).where(VendorLedger.vendor_id == vendor_id).order_by(VendorLedger.created_at.desc(), VendorLedger.id.desc())
    
    result = await db.execute(stmt)
    rows = result.all() # list of (VendorLedger, Decimal)
    
    entries = []
    for entry, running_balance in rows:
        # Compute clears_at date for pending entries (7 days after creation)
        clears_at = None
        if entry.status == 'pending':
            clears_at = (entry.created_at + timedelta(days=7)).date().isoformat()
            
        entries.append({
            "id": entry.id,
            "entry_type": entry.entry_type,
            "order_id": entry.order_id,
            "return_id": entry.return_id,
            "withdrawal_id": entry.withdrawal_id,
            "credit_amount": float(entry.credit_amount),
            "debit_amount": float(entry.debit_amount),
            "running_balance": float(running_balance),
            "status": entry.status,
            "clears_at": clears_at,
            "description": entry.description,
            "created_by": entry.created_by,
            "created_at": entry.created_at.isoformat() if entry.created_at else None
        })
    return entries

async def get_available_balance(db: AsyncSession, vendor_id: int) -> Decimal:
    """Computes the total cleared/settled balance for the vendor."""
    stmt = select(func.sum(VendorLedger.credit_amount - VendorLedger.debit_amount)).where(
        VendorLedger.vendor_id == vendor_id,
        VendorLedger.status == 'cleared'
    )
    res = await db.execute(stmt)
    return res.scalar() or Decimal('0.00')

async def get_pending_balance(db: AsyncSession, vendor_id: int) -> Decimal:
    """Computes the total pending balance (sales within 7-day window)."""
    stmt = select(func.sum(VendorLedger.credit_amount - VendorLedger.debit_amount)).where(
        VendorLedger.vendor_id == vendor_id,
        VendorLedger.status == 'pending'
    )
    res = await db.execute(stmt)
    return res.scalar() or Decimal('0.00')

async def get_total_withdrawn(db: AsyncSession, vendor_id: int) -> Decimal:
    """Computes the historical total amount withdrawn."""
    stmt = select(func.sum(VendorLedger.debit_amount)).where(
        VendorLedger.vendor_id == vendor_id,
        VendorLedger.entry_type == 'withdrawal_debit'
    )
    res = await db.execute(stmt)
    return res.scalar() or Decimal('0.00')

async def sweep_pending_to_cleared(db: AsyncSession):
    """Transition pending sale credits older than 7 days to cleared in bulk."""
    cutoff = datetime.utcnow() - timedelta(days=7)
    stmt = update(VendorLedger).where(
        VendorLedger.status == 'pending',
        VendorLedger.entry_type == 'sale_credit',
        VendorLedger.created_at <= cutoff
    ).values(status='cleared')
    
    result = await db.execute(stmt)
    logger.info(f"Swept {result.rowcount} pending ledger entries to cleared.")

async def handle_order_delivered(db: AsyncSession, order_id: int, vendor_id: int, commission_rate_pct: Decimal):
    """Processes delivered order credits inside the ledger."""
    # Check if sale_credit already exists for this order
    existing_stmt = select(VendorLedger).where(
        VendorLedger.order_id == order_id,
        VendorLedger.entry_type == "sale_credit"
    )
    existing_res = await db.execute(existing_stmt)
    if existing_res.scalars().first():
        logger.info(f"Sale credit already exists for order {order_id}. Skipping.")
        return

    # Fetch order details
    from app.models.order import VendorOrder
    order_stmt = select(VendorOrder).where(VendorOrder.id == order_id)
    order_res = await db.execute(order_stmt)
    order = order_res.scalars().first()
    if not order:
        logger.error(f"Order {order_id} not found when processing delivered ledger credit.")
        return

    price = order.total_price
    # Commission = 10% + Rs 20
    commission = (price * (commission_rate_pct / Decimal('100.00'))) + Decimal('20.00')
    shipping = Decimal('60.00') # Forward shipping fee
    taxes = price * Decimal('0.02') # TCS 1% + TDS 1%
    credit_amount = price - commission - shipping - taxes

    description = f"Sale Credit — Order {order.order_name} (Price: Rs. {price:.2f}, Comm: Rs. {commission:.2f}, Shipping: Rs. {shipping:.2f}, Taxes: Rs. {taxes:.2f})"
    
    await post_ledger_entry(
        db=db,
        vendor_id=vendor_id,
        entry_type="sale_credit",
        credit=credit_amount,
        debit=Decimal('0.00'),
        status="pending",
        description=description,
        order_id=order_id,
        created_by="system"
    )

async def handle_order_cancelled(db: AsyncSession, order_id: int, vendor_id: int):
    """Handles order cancellations and RTO safety guards in the ledger."""
    # Fetch order details
    from app.models.order import VendorOrder
    order_stmt = select(VendorOrder).where(VendorOrder.id == order_id)
    order_res = await db.execute(order_stmt)
    order = order_res.scalars().first()
    if not order:
        logger.error(f"Order {order_id} not found when processing cancellation ledger entries.")
        return

    # RTO Event: If the order was already shipped/fulfilled
    if order.tracking_number or order.fulfillment_status == 'fulfilled':
        # Check if sale_credit was already posted
        existing_credit_stmt = select(VendorLedger).where(
            VendorLedger.order_id == order_id,
            VendorLedger.entry_type == "sale_credit"
        )
        existing_credit_res = await db.execute(existing_credit_stmt)
        existing_credit = existing_credit_res.scalars().first()
        
        if existing_credit:
            # Reversal: Debit the exact amount credited
            credit_val = existing_credit.credit_amount
            # If the original credit was pending, mark it as cleared first to remove it from pending and net it out in cleared
            if existing_credit.status == "pending":
                existing_credit.status = "cleared"
                db.add(existing_credit)
                
            await post_ledger_entry(
                db=db,
                vendor_id=vendor_id,
                entry_type="sale_reversal",
                credit=Decimal('0.00'),
                debit=credit_val,
                status="cleared",
                description=f"RTO Sale Reversal — Order {order.order_name}",
                order_id=order_id,
                created_by="system"
            )
            
        # Always charge forward shipping fee of Rs. 60 for attempted delivery (RTO)
        await post_ledger_entry(
            db=db,
            vendor_id=vendor_id,
            entry_type="rto_shipping_charge",
            credit=Decimal('0.00'),
            debit=Decimal('60.00'),
            status="cleared",
            description=f"RTO Forward Shipping Loss — Order {order.order_name}",
            order_id=order_id,
            created_by="system"
        )

async def handle_return_refunded(db: AsyncSession, return_id: int, vendor_id: int):
    """Processes return payouts reversals and reverse logistics deductions when a return is marked refunded."""
    # Fetch return details
    from app.models.return_ import VendorReturn
    return_stmt = select(VendorReturn).where(VendorReturn.id == return_id)
    return_res = await db.execute(return_stmt)
    r = return_res.scalars().first()
    if not r:
        logger.error(f"Return request {return_id} not found when processing refund entries.")
        return

    # Check original sale credit
    credit_stmt = select(VendorLedger).where(
        VendorLedger.vendor_id == vendor_id,
        VendorLedger.order_id == r.order_id,
        VendorLedger.entry_type == "sale_credit"
    )
    credit_res = await db.execute(credit_stmt)
    credit_entry = credit_res.scalars().first()

    if credit_entry:
        reversal_debit = credit_entry.credit_amount
        # If the original credit was pending, mark it as cleared first to remove it from pending and net it out in cleared
        if credit_entry.status == "pending":
            credit_entry.status = "cleared"
            db.add(credit_entry)
    else:
        # Fallback to standard math if the original credit doesn't exist
        price = r.refund_amount if r.refund_amount is not None else Decimal('0.00')
        commission = (price * Decimal('0.10')) + Decimal('20.00')
        shipping = Decimal('60.00')
        taxes = price * Decimal('0.02')
        reversal_debit = price - commission - shipping - taxes
        if reversal_debit < 0:
            reversal_debit = Decimal('0.00')

    # Post sale reversal
    await post_ledger_entry(
        db=db,
        vendor_id=vendor_id,
        entry_type="sale_reversal",
        credit=Decimal('0.00'),
        debit=reversal_debit,
        status="cleared",
        description=f"Return Sale Reversal — Return #{r.id} for Order {r.order_name}",
        order_id=r.order_id,
        return_id=r.id,
        created_by="system"
    )

    # Post return shipping charge (flat Rs. 80 reverse fee)
    await post_ledger_entry(
        db=db,
        vendor_id=vendor_id,
        entry_type="return_shipping_charge",
        credit=Decimal('0.00'),
        debit=Decimal('80.00'),
        status="cleared",
        description=f"Return Shipping Courier Fee — Return #{r.id} for Order {r.order_name}",
        order_id=r.order_id,
        return_id=r.id,
        created_by="system"
    )

async def handle_return_replaced(db: AsyncSession, return_id: int, vendor_id: int):
    """Processes return replacements (reverse shipping fee + forward shipping fee for replacement, no product credit reversal)."""
    # Fetch return details
    from app.models.return_ import VendorReturn
    return_stmt = select(VendorReturn).where(VendorReturn.id == return_id)
    return_res = await db.execute(return_stmt)
    r = return_res.scalars().first()
    if not r:
        logger.error(f"Return request {return_id} not found when processing replacement entries.")
        return

    # If the original credit was pending, mark it as cleared first to remove it from pending and net it out in cleared
    credit_stmt = select(VendorLedger).where(
        VendorLedger.vendor_id == vendor_id,
        VendorLedger.order_id == r.order_id,
        VendorLedger.entry_type == "sale_credit"
    )
    credit_res = await db.execute(credit_stmt)
    credit_entry = credit_res.scalars().first()
    if credit_entry and credit_entry.status == "pending":
        credit_entry.status = "cleared"
        db.add(credit_entry)

    # Post return shipping charge (flat Rs. 80 reverse fee)
    await post_ledger_entry(
        db=db,
        vendor_id=vendor_id,
        entry_type="return_shipping_charge",
        credit=Decimal('0.00'),
        debit=Decimal('80.00'),
        status="cleared",
        description=f"Return Shipping Courier Fee — Return #{r.id} for Order {r.order_name}",
        order_id=r.order_id,
        return_id=r.id,
        created_by="system"
    )

    # Post replacement shipping charge (flat Rs. 60 forward fee for sending replacement)
    await post_ledger_entry(
        db=db,
        vendor_id=vendor_id,
        entry_type="replacement_shipping_charge",
        credit=Decimal('0.00'),
        debit=Decimal('60.00'),
        status="cleared",
        description=f"Replacement Shipping Courier Fee — Return #{r.id} for Order {r.order_name}",
        order_id=r.order_id,
        return_id=r.id,
        created_by="system"
    )


