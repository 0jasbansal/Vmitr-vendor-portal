import logging
import httpx
from datetime import datetime, timedelta
from typing import Dict, Optional
from app.config import settings

logger = logging.getLogger(__name__)

class ShiprocketService:
    def __init__(self):
        self.base_url = "https://apiv2.shiprocket.in/v1/external"
        self._token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

    def _is_placeholder_config(self) -> bool:
        email = settings.SHIPROCKET_EMAIL
        pwd = settings.SHIPROCKET_PASSWORD
        return (
            not email or 
            not pwd or 
            "placeholder" in email.lower() or 
            "example.com" in email.lower() or 
            "placeholder" in pwd.lower()
        )

    async def authenticate(self) -> Optional[str]:
        # If credentials are placeholders, bypass authentication and return mock token
        if self._is_placeholder_config():
            logger.warning("Shiprocket credentials not configured or placeholders. Using MOCK mode.")
            return "mock_shiprocket_jwt_token"

        if self._token and self._token_expires_at and datetime.utcnow() < self._token_expires_at:
            return self._token

        url = f"{self.base_url}/auth/login"
        payload = {
            "email": settings.SHIPROCKET_EMAIL,
            "password": settings.SHIPROCKET_PASSWORD
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, timeout=15.0)
                response.raise_for_status()
                data = response.json()
                token = data.get("token")
                if token:
                    self._token = token
                    # Shiprocket tokens typically expire in 24 hours, cache for 23 hours to be safe
                    self._token_expires_at = datetime.utcnow() + timedelta(hours=23)
                    logger.info("Successfully authenticated with Shiprocket API.")
                    return token
            except Exception as e:
                logger.error(f"Shiprocket authentication failed: {e}")
        return None

    async def _get_headers(self) -> Dict[str, str]:
        token = await self.authenticate()
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    async def create_return_order(self, order_data: Dict) -> Dict:
        """
        Creates a reverse pickup return order in Shiprocket.
        """
        if self._is_placeholder_config():
            logger.info("Bypassing Shiprocket API. Generating mock return order.")
            import random
            mock_order_id = random.randint(1000000, 9999999)
            mock_shipment_id = random.randint(1000000, 9999999)
            return {
                "order_id": mock_order_id,
                "shipment_id": mock_shipment_id,
                "status": "NEW",
                "status_code": 1
            }

        url = f"{self.base_url}/orders/create/return"
        headers = await self._get_headers()
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=order_data, headers=headers, timeout=30.0)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Shiprocket create_return_order API error: {e}")
                if hasattr(e, 'response') and e.response:
                    logger.error(f"Response: {e.response.text}")
                return {}

    async def generate_awb(self, shipment_id: int) -> Dict:
        """
        Assigns an AWB (courier tracking code) to the shipment.
        """
        if self._is_placeholder_config():
            import random
            logger.info(f"Bypassing Shiprocket API. Generating mock AWB for shipment {shipment_id}.")
            mock_awb = f"SRR{random.randint(100000000, 999999999)}"
            return {
                "awb_assign_status": 1,
                "response": {
                    "data": {
                        "awb_code": mock_awb,
                        "courier_name": "Delhivery Reverse",
                        "shipment_id": shipment_id
                    }
                }
            }

        url = f"{self.base_url}/courier/assign/awb"
        headers = await self._get_headers()
        payload = {"shipment_id": shipment_id}
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, headers=headers, timeout=20.0)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Shiprocket generate_awb API error: {e}")
                return {}

    async def generate_label(self, shipment_id: int) -> Dict:
        """
        Generates and retrieves the printable shipping label PDF URL for a shipment.
        """
        if self._is_placeholder_config():
            logger.info(f"Bypassing Shiprocket API. Generating mock label URL for shipment {shipment_id}.")
            return {
                "label_created": 1,
                "label_url": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
            }

        url = f"{self.base_url}/courier/generate/label"
        headers = await self._get_headers()
        payload = {"shipment_id": [shipment_id]}
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(url, json=payload, headers=headers, timeout=20.0)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Shiprocket generate_label API error: {e}")
                return {}

    async def track_shipment(self, awb: str) -> Dict:
        """
        Tracks a shipment in real-time by its AWB number.
        """
        if self._is_placeholder_config():
            logger.info(f"Bypassing Shiprocket API. Generating mock tracking for AWB {awb}.")
            return {
                "tracking_data": {
                    "track_status": 1,
                    "shipment_status": "Out for Pickup"
                }
            }

        url = f"{self.base_url}/courier/track/awb/{awb}"
        headers = await self._get_headers()
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, headers=headers, timeout=15.0)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.error(f"Shiprocket track_shipment API error: {e}")
                return {}

shiprocket_client = ShiprocketService()
