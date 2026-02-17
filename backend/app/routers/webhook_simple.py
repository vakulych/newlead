"""
Simplified Facebook Webhook Router (NO DATABASE)
Stores everything in Redis only
"""
from fastapi import APIRouter, Request, HTTPException
from loguru import logger
import json
import hmac
import hashlib

from app.config import settings
from app.services.redis_queue import add_lead_to_queue
from app.services.telegram import notify_new_lead
from app.utils.geo import parse_phone_country


router = APIRouter()


@router.get("/facebook")
async def verify_webhook(request: Request):
    """
    Facebook webhook verification
    """
    params = request.query_params
    
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")
    
    logger.info(f"📞 FB Webhook verification: mode={mode}, token={token}")
    
    if mode == "subscribe" and token == settings.FB_VERIFY_TOKEN:
        logger.success("✅ FB Webhook verified successfully")
        return int(challenge)
    else:
        logger.error("❌ FB Webhook verification failed")
        raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/facebook")
async def receive_webhook(request: Request):
    """
    Receive lead from Facebook
    """
    try:
        # Get body
        body = await request.body()
        body_str = body.decode('utf-8')
        
        logger.info(f"📩 FB Webhook received: {body_str[:200]}")
        
        # Verify signature (optional but recommended)
        signature = request.headers.get("X-Hub-Signature-256", "")
        if signature and settings.FB_APP_SECRET:
            expected_signature = "sha256=" + hmac.new(
                settings.FB_APP_SECRET.encode('utf-8'),
                body,
                hashlib.sha256
            ).hexdigest()
            
            if signature != expected_signature:
                logger.error("❌ Invalid signature")
                raise HTTPException(status_code=403, detail="Invalid signature")
        
        # Parse JSON
        data = json.loads(body_str)
        
        # Process entries
        entries = data.get("entry", [])
        
        for entry in entries:
            changes = entry.get("changes", [])
            
            for change in changes:
                value = change.get("value", {})
                
                if change.get("field") == "leadgen":
                    leadgen_id = value.get("leadgen_id")
                    form_id = value.get("form_id")
                    page_id = value.get("page_id")
                    
                    logger.info(
                        f"📝 New lead: "
                        f"leadgen_id={leadgen_id}, "
                        f"form_id={form_id}"
                    )
                    
                    # Fetch lead data from FB
                    lead_data = await fetch_lead_from_fb(leadgen_id)
                    
                    if lead_data:
                        # Process lead
                        await process_lead(lead_data, form_id)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.exception(f"Error processing webhook: {e}")
        # Return 200 anyway (FB requirement)
        return {"status": "error", "message": str(e)}


async def fetch_lead_from_fb(leadgen_id: str):
    """
    Fetch lead details from Facebook Graph API
    """
    try:
        import httpx
        
        url = f"https://graph.facebook.com/v18.0/{leadgen_id}"
        params = {
            "access_token": settings.FB_ACCESS_TOKEN,
            "fields": "field_data"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                
                # Parse field_data
                field_data = data.get("field_data", [])
                lead = {}
                
                for field in field_data:
                    name = field.get("name", "").lower()
                    values = field.get("values", [])
                    value = values[0] if values else ""
                    
                    # Map fields
                    if "first" in name or name == "name":
                        lead["firstname"] = value
                    elif "last" in name or "surname" in name:
                        lead["lastname"] = value
                    elif "email" in name:
                        lead["email"] = value
                    elif "phone" in name:
                        lead["phone"] = value
                
                logger.info(f"✅ Lead fetched: {lead.get('email')}")
                return lead
            else:
                logger.error(f"❌ FB API error: {response.status_code}")
                return None
                
    except Exception as e:
        logger.exception(f"Error fetching lead from FB: {e}")
        return None


async def process_lead(lead_data: dict, form_id: str):
    """
    Process lead and add to Redis queue
    """
    try:
        phone = lead_data.get("phone", "")
        
        # Determine country from phone
        geo = parse_phone_country(phone)
        if not geo:
            geo = "UNKNOWN"
            logger.warning(f"⚠️ Could not determine country from phone: {phone}")
        
        # For now, default OS to iOS (will be enhanced later with Graph API)
        os = "iOS"
        
        # Create lead object
        lead = {
            "lead_id": str(hash(f"{phone}{lead_data.get('email')}")),
            "firstname": lead_data.get("firstname", ""),
            "lastname": lead_data.get("lastname", ""),
            "email": lead_data.get("email", ""),
            "phone": phone,
            "geo": geo,
            "os": os,
            "lang": "EN",  # Default
            "form_id": form_id
        }
        
        # Add to Redis queue
        buyer_id = 1  # Default buyer (will be enhanced with form_id mapping)
        
        await add_lead_to_queue(
            buyer_id=buyer_id,
            os=os,
            geo=geo,
            lead_data=lead
        )
        
        logger.success(
            f"✅ Lead added to queue: "
            f"lead_id={lead['lead_id']}, geo={geo}, os={os}"
        )
        
        # Notify Telegram
        await notify_new_lead(
            lead_id=lead['lead_id'],
            geo=geo,
            email=lead['email'],
            phone=phone
        )
        
    except Exception as e:
        logger.exception(f"Error processing lead: {e}")
