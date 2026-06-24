import logging
from typing import Dict, Optional
import httpx
from app.config import settings

logger = logging.getLogger(__name__)


class ShopifyService:
    _cached_location_id: Optional[int] = None

    def __init__(self):
        pass

    @property
    def shop_url(self) -> str:
        return settings.SHOPIFY_STORE

    @property
    def api_key(self) -> str:
        return settings.SHOPIFY_API_KEY

    @property
    def api_password(self) -> str:
        return settings.SHOPIFY_API_PASSWORD

    @property
    def api_version(self) -> str:
        return settings.SHOPIFY_API_VERSION

    @property
    def base_url(self) -> str:
        return f"https://{self.shop_url}/admin/api/{self.api_version}"

    @property
    def auth(self) -> tuple:
        return (self.api_key, self.api_password)

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        # Check if we should use X-Shopify-Access-Token header instead of Basic Auth
        if self.api_password and (self.api_password.startswith("shpat_") or not self.api_key or self.api_key == "your_api_key" or self.api_key == ""):
            headers["X-Shopify-Access-Token"] = self.api_password
        return headers

    async def _request(self, method: str, endpoint: str, data: Optional[Dict] = None, params: Optional[Dict] = None) -> Dict:
        if not self.shop_url or not self.api_password:
            logger.error("Shopify credentials not configured.")
            return {}
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        # Decide if basic auth or token header should be used
        auth_val = self.auth
        if self.api_password and (self.api_password.startswith("shpat_") or not self.api_key or self.api_key == "your_api_key" or self.api_key == ""):
            auth_val = None

        async with httpx.AsyncClient() as client:
            try:
                response = await client.request(
                    method=method, url=url, auth=auth_val,
                    headers=self._get_headers(), json=data, params=params, timeout=30.0
                )
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                logger.error(f"Shopify API Error: {method} {url} - {str(e)}")
                if hasattr(e, 'response') and e.response:
                    logger.error(f"Response: {e.response.text}")
                return {}

    async def create_product(self, product_data: Dict) -> Dict:
        payload = {"product": product_data}
        return await self._request("POST", "products.json", data=payload)

    async def update_product(self, product_id: str, product_data: Dict) -> Dict:
        payload = {"product": product_data}
        return await self._request("PUT", f"products/{product_id}.json", data=payload)

    async def delete_product(self, product_id: str) -> bool:
        res = await self._request("DELETE", f"products/{product_id}.json")
        return res is not None

    async def get_product(self, product_id: str) -> Dict:
        return await self._request("GET", f"products/{product_id}.json")

    async def get_variant(self, variant_id: str) -> Dict:
        return await self._request("GET", f"variants/{variant_id}.json")

    async def get_locations(self) -> Dict:
        return await self._request("GET", "locations.json")

    async def get_primary_location_id(self) -> Optional[int]:
        if ShopifyService._cached_location_id:
            return ShopifyService._cached_location_id
        
        res = await self.get_locations()
        if res and "locations" in res and res["locations"]:
            for loc in res["locations"]:
                if loc.get("active", True):
                    ShopifyService._cached_location_id = loc["id"]
                    return loc["id"]
        return None

    async def set_inventory_level(self, inventory_item_id: int, location_id: int, quantity: int) -> Dict:
        payload = {
            "location_id": location_id,
            "inventory_item_id": inventory_item_id,
            "available": quantity
        }
        return await self._request("POST", "inventory_levels/set.json", data=payload)

    async def update_inventory(self, variant_id: str, quantity: int) -> bool:
        if not variant_id:
            return False
        
        variant_res = await self.get_variant(variant_id)
        if not variant_res or "variant" not in variant_res:
            logger.error(f"Could not fetch variant {variant_id} details for inventory update.")
            return False
        
        inventory_item_id = variant_res["variant"].get("inventory_item_id")
        if not inventory_item_id:
            logger.error(f"Variant {variant_id} does not have an inventory_item_id.")
            return False
            
        location_id = await self.get_primary_location_id()
        if not location_id:
            logger.error("Could not determine primary location ID for Shopify store.")
            return False
            
        res = await self.set_inventory_level(inventory_item_id, location_id, quantity)
        return res is not None

    async def get_orders(self, params: Optional[Dict] = None) -> Dict:
        return await self._request("GET", "orders.json", params=params)

    async def get_order(self, order_id: str) -> Dict:
        return await self._request("GET", f"orders/{order_id}.json")

    async def fulfill_order(self, order_id: str, fulfillment_data: Dict) -> Dict:
        payload = {"fulfillment": fulfillment_data}
        return await self._request("POST", f"orders/{order_id}/fulfillments.json", data=payload)

    async def create_webhook(self, topic: str, address: str) -> Dict:
        payload = {"webhook": {"topic": topic, "address": address, "format": "json"}}
        return await self._request("POST", "webhooks.json", data=payload)


shopify_client = ShopifyService()

