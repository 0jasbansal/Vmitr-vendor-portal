import logging
import uuid
from datetime import datetime
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.models.order import VendorOrder
import httpx

logger = logging.getLogger(__name__)

# Global dictionary to track active mock calls in memory
# Key: call_sid, Value: dict containing call details
MOCK_ACTIVE_CALLS = {}

class CallService:
    @staticmethod
    async def trigger_confirmation_call(
        db: AsyncSession,
        shopify_order_id: str,
        phone: str,
        customer_name: str
    ):
        """
        Triggers an automatic order confirmation call.
        If Twilio credentials are provided, makes a real API request to Twilio.
        Otherwise, falls back to Mock Mode and registers the call in memory.
        """
        if not phone:
            logger.warning(f"No phone number provided for Shopify order {shopify_order_id}. Cannot trigger confirmation call.")
            return None

        # Clean/format phone number for Twilio (usually needs + prefix)
        clean_phone = phone.strip()
        if not clean_phone.startswith("+"):
            # Assume India (+91) if 10 digits and no prefix, fallback to standard formatting
            if len(clean_phone) == 10:
                clean_phone = f"+91{clean_phone}"
            else:
                # Add + if it looks like a country code is there but lacks +
                clean_phone = f"+{clean_phone}"

        use_twilio = bool(
            settings.TWILIO_ACCOUNT_SID and 
            settings.TWILIO_AUTH_TOKEN and 
            settings.TWILIO_PHONE_NUMBER
        )

        call_sid = ""
        
        if use_twilio:
            logger.info(f"Triggering REAL Twilio confirmation call to {clean_phone} for order {shopify_order_id}...")
            url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Calls.json"
            callback_url = f"{settings.PORTAL_URL.rstrip('/')}/api/orders/confirm-call/twiml?shopify_order_id={shopify_order_id}"
            
            payload = {
                "To": clean_phone,
                "From": settings.TWILIO_PHONE_NUMBER,
                "Url": callback_url,
                "Method": "POST"
            }
            
            auth = (settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            
            async with httpx.AsyncClient() as client:
                try:
                    resp = await client.post(url, data=payload, auth=auth)
                    resp.raise_for_status()
                    resp_data = resp.json()
                    call_sid = resp_data.get("sid", "")
                    logger.info(f"Twilio call successfully placed. SID: {call_sid}")
                except Exception as e:
                    logger.error(f"Failed to place Twilio call: {e}", exc_info=True)
                    # Fallback to mock call if API request fails
                    call_sid = f"MOCK-ERR-{uuid.uuid4()}"
        else:
            # Mock Mode
            call_sid = f"MOCK-{uuid.uuid4()}"
            logger.info(f"[MOCK MODE] Simulating order confirmation call for Shopify Order: {shopify_order_id} (Customer: {customer_name}, Phone: {clean_phone})")
            
            MOCK_ACTIVE_CALLS[call_sid] = {
                "call_sid": call_sid,
                "shopify_order_id": shopify_order_id,
                "phone": clean_phone,
                "customer_name": customer_name,
                "status": "ringing",
                "created_at": datetime.utcnow().isoformat()
            }
            logger.info(f"[MOCK MODE] Registered call SID: {call_sid}. To simulate response, visit the call-simulator dashboard.")

        # Update all split vendor orders with this shopify_order_id
        if call_sid:
            stmt = (
                update(VendorOrder)
                .where(VendorOrder.shopify_order_id == shopify_order_id)
                .values(
                    confirmation_call_sid=call_sid,
                    confirmation_status="pending_call"
                )
            )
            await db.execute(stmt)
            await db.commit()
            logger.info(f"Updated VendorOrder records for Shopify Order {shopify_order_id} with Call SID {call_sid}")

        return call_sid

call_service = CallService()
