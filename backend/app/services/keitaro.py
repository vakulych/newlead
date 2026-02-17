"""
Keitaro Postback Service
Sends conversion notifications to Keitaro tracker
"""
import httpx
from loguru import logger
from typing import Optional
from app.config import settings


async def send_keitaro_postback(
    click_id: Optional[str],
    status: str = "lead",
    revenue: Optional[float] = None
) -> bool:
    """
    Send postback to Keitaro
    
    Args:
        click_id: Click ID from Keitaro
        status: Conversion status (lead, ftd, etc)
        revenue: Optional revenue amount
    
    Returns:
        bool: Success status
    """
    try:
        # Skip if no Keitaro configured
        keitaro_url = getattr(settings, 'KEITARO_URL', None)
        keitaro_token = getattr(settings, 'KEITARO_API_TOKEN', None)
        
        if not keitaro_url or not click_id:
            logger.debug("Keitaro postback skipped (not configured or no click_id)")
            return False
        
        # Build postback URL
        url = f"{keitaro_url}/postback"
        
        params = {
            "click_id": click_id,
            "status": status
        }
        
        if revenue:
            params["revenue"] = revenue
        
        if keitaro_token:
            params["token"] = keitaro_token
        
        logger.info(f"📊 Sending Keitaro postback: click_id={click_id}, status={status}")
        
        # Send postback
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url, params=params)
            
            if response.status_code == 200:
                logger.success(f"✅ Keitaro postback sent successfully")
                return True
            else:
                logger.error(f"❌ Keitaro postback failed: {response.status_code}")
                return False
                
    except Exception as e:
        logger.exception(f"Error sending Keitaro postback: {e}")
        return False
