"""
Facebook Integration Service
- Webhook verification and processing
- Graph API for lead data and targeting info
"""
import httpx
import hmac
import hashlib
from loguru import logger
from typing import Optional, Dict, Any
from app.config import settings


class FacebookService:
    """Facebook Graph API and Webhook handler"""
    
    @staticmethod
    def verify_webhook_signature(payload: bytes, signature: str) -> bool:
        """
        Verify Facebook webhook signature
        
        Args:
            payload: Request body (bytes)
            signature: X-Hub-Signature-256 header value
        
        Returns:
            bool: True if signature is valid
        """
        try:
            # Expected format: sha256=<hash>
            if not signature.startswith("sha256="):
                logger.error("Invalid signature format")
                return False
            
            expected_signature = signature.split("=")[1]
            
            # Calculate HMAC
            calculated = hmac.new(
                settings.FB_APP_SECRET.encode(),
                payload,
                hashlib.sha256
            ).hexdigest()
            
            # Compare
            is_valid = hmac.compare_digest(calculated, expected_signature)
            
            if is_valid:
                logger.debug("✅ Facebook webhook signature verified")
            else:
                logger.error("❌ Facebook webhook signature verification failed")
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Error verifying webhook signature: {e}")
            return False
    
    @staticmethod
    async def get_lead_data(lead_id: str) -> Optional[Dict[str, Any]]:
        """
        Get lead data from Facebook Graph API
        
        Args:
            lead_id: Facebook lead ID
        
        Returns:
            Optional[Dict]: Lead data or None
        """
        try:
            url = (
                f"{settings.FB_GRAPH_API_URL}/"
                f"{settings.FB_GRAPH_API_VERSION}/"
                f"{lead_id}"
            )
            
            params = {
                "access_token": settings.FB_ACCESS_TOKEN,
                "fields": "id,created_time,field_data"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    logger.debug(f"📘 Fetched lead data from FB: {lead_id}")
                    return data
                else:
                    logger.error(
                        f"📘 FB API error: "
                        f"status={response.status_code}, "
                        f"response={response.text}"
                    )
                    return None
                    
        except Exception as e:
            logger.error(f"📘 Failed to fetch lead data: {e}")
            return None
    
    @staticmethod
    async def get_adgroup_targeting(adgroup_id: str) -> Optional[Dict[str, Any]]:
        """
        Get targeting info from adgroup (to detect OS/Platform)
        
        Args:
            adgroup_id: Facebook adgroup/adset ID
        
        Returns:
            Optional[Dict]: Targeting data or None
        """
        try:
            url = (
                f"{settings.FB_GRAPH_API_URL}/"
                f"{settings.FB_GRAPH_API_VERSION}/"
                f"{adgroup_id}"
            )
            
            params = {
                "access_token": settings.FB_ACCESS_TOKEN,
                "fields": "targeting"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    logger.debug(f"📘 Fetched targeting from adgroup: {adgroup_id}")
                    return data.get("targeting", {})
                else:
                    logger.error(
                        f"📘 FB API error fetching targeting: "
                        f"status={response.status_code}"
                    )
                    return None
                    
        except Exception as e:
            logger.error(f"📘 Failed to fetch targeting: {e}")
            return None
    
    @staticmethod
    def extract_os_from_targeting(targeting: Dict[str, Any]) -> Optional[str]:
        """
        Extract OS from targeting data
        
        Args:
            targeting: Targeting dictionary from FB
        
        Returns:
            Optional[str]: 'iOS' or 'Android' or None
        """
        try:
            # Check user_os field
            user_os = targeting.get("user_os", [])
            
            if user_os:
                # user_os is array like ['iOS', 'Android']
                if isinstance(user_os, list):
                    # Take first one
                    os = user_os[0]
                    if "iOS" in os or "iPhone" in os:
                        return "iOS"
                    elif "Android" in os:
                        return "Android"
            
            # Check device_platforms
            device_platforms = targeting.get("device_platforms", [])
            
            if "mobile" in device_platforms:
                # If mobile but no specific OS, return None (will need donor detection)
                return None
            
            # Check publisher_platforms
            publisher_platforms = targeting.get("publisher_platforms", [])
            
            if "instagram" in publisher_platforms:
                # Instagram is mostly mobile, but can't determine OS
                return None
            
            logger.debug(f"Could not extract OS from targeting: {targeting}")
            return None
            
        except Exception as e:
            logger.error(f"Error extracting OS from targeting: {e}")
            return None
    
    @staticmethod
    def parse_field_data(field_data: list) -> Dict[str, str]:
        """
        Parse field_data array from FB lead
        
        Args:
            field_data: Array of {name: "...", values: [...]}
        
        Returns:
            Dict[str, str]: Parsed fields
        """
        parsed = {}
        
        try:
            for field in field_data:
                name = field.get("name", "")
                values = field.get("values", [])
                
                if values:
                    # Take first value
                    value = values[0]
                    parsed[name] = value
            
            logger.debug(f"Parsed field data: {list(parsed.keys())}")
            return parsed
            
        except Exception as e:
            logger.error(f"Error parsing field data: {e}")
            return {}


# Export singleton
facebook_service = FacebookService()
