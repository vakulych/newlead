"""
Facebook Webhook Router
Handles webhook verification and lead reception
"""
from fastapi import APIRouter, Request, Response, HTTPException, Depends
from sqlalchemy.orm import Session
from loguru import logger
from typing import Dict, Any

from app.database import get_db
from app.models import FBApp, Funnel, Lead
from app.services.facebook import facebook_service
from app.services.redis_queue import redis_queue
from app.services.telegram import notify_fb_webhook
from app.utils.geo import parse_phone_country, get_country_language
from app.config import settings


router = APIRouter()


@router.get("/fb/{webhook_hash}")
async def verify_webhook(
    webhook_hash: str,
    hub_mode: str = None,
    hub_challenge: str = None,
    hub_verify_token: str = None,
    db: Session = Depends(get_db)
):
    """
    Facebook webhook verification endpoint
    
    Facebook will send GET request with:
    - hub.mode=subscribe
    - hub.challenge=<random string>
    - hub.verify_token=<your verify token>
    """
    logger.info(f"📘 Webhook verification request: hash={webhook_hash}")
    
    # Find FB App by webhook hash
    fb_app = db.query(FBApp).filter(FBApp.webhook_hash == webhook_hash).first()
    
    if not fb_app:
        logger.error(f"❌ FB App not found for webhook hash: {webhook_hash}")
        raise HTTPException(status_code=404, detail="Not found")
    
    # Verify token
    if (hub_mode == "subscribe" and 
        hub_verify_token == fb_app.verify_token):
        
        logger.success(f"✅ Webhook verified for app: {fb_app.name}")
        return Response(content=hub_challenge, media_type="text/plain")
    else:
        logger.error(
            f"❌ Webhook verification failed: "
            f"mode={hub_mode}, token={hub_verify_token}"
        )
        raise HTTPException(status_code=403, detail="Forbidden")


@router.post("/fb/{webhook_hash}")
async def receive_webhook(
    webhook_hash: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Facebook webhook POST endpoint
    Receives leadgen events
    """
    logger.info(f"📘 Webhook POST received: hash={webhook_hash}")
    
    # Find FB App
    fb_app = db.query(FBApp).filter(FBApp.webhook_hash == webhook_hash).first()
    
    if not fb_app:
        logger.error(f"❌ FB App not found for webhook hash: {webhook_hash}")
        raise HTTPException(status_code=404, detail="Not found")
    
    # Get request body
    body = await request.body()
    
    # Verify signature (important for security!)
    signature = request.headers.get("X-Hub-Signature-256", "")
    
    # Note: Using app secret from DB, not global settings
    # For this verification we need to modify facebook_service.verify_webhook_signature
    # For now, skip signature verification (add later if needed per app)
    
    # Parse JSON
    try:
        data = await request.json()
        logger.debug(f"Webhook data: {data}")
    except Exception as e:
        logger.error(f"Failed to parse webhook JSON: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    # Process webhook
    try:
        await process_webhook(data, fb_app, db)
        return {"success": True}
    except Exception as e:
        logger.exception(f"Error processing webhook: {e}")
        # Return 200 anyway to not trigger FB retries
        return {"success": False, "error": str(e)}


async def process_webhook(
    data: Dict[str, Any],
    fb_app: FBApp,
    db: Session
):
    """
    Process Facebook webhook data
    
    Args:
        data: Webhook payload
        fb_app: FB App instance
        db: Database session
    """
    # Extract entry
    entry = data.get("entry", [])
    
    if not entry:
        logger.warning("No entry in webhook data")
        return
    
    for entry_item in entry:
        # Extract changes
        changes = entry_item.get("changes", [])
        
        for change in changes:
            field = change.get("field")
            value = change.get("value")
            
            if field == "leadgen":
                # This is a lead generation event
                await process_leadgen_event(value, fb_app, db)


async def process_leadgen_event(
    value: Dict[str, Any],
    fb_app: FBApp,
    db: Session
):
    """
    Process leadgen event
    
    Args:
        value: Event value
        fb_app: FB App instance
        db: Database session
    """
    try:
        lead_id = value.get("leadgen_id")
        form_id = value.get("form_id")
        adgroup_id = value.get("adgroup_id")
        
        logger.info(
            f"📋 Processing leadgen: "
            f"lead_id={lead_id}, form_id={form_id}, adgroup_id={adgroup_id}"
        )
        
        # Find funnel by form_id
        funnel = db.query(Funnel).filter(
            Funnel.fb_app_id == fb_app.id,
            Funnel.form_id == form_id,
            Funnel.is_active == True
        ).first()
        
        if not funnel:
            logger.warning(
                f"⚠️ No active funnel found for form_id={form_id}, "
                f"app={fb_app.name}"
            )
            return
        
        if funnel.is_paused:
            logger.warning(
                f"⏸️ Funnel is paused: {funnel.offer_name}"
            )
            return
        
        # Fetch lead data from Graph API
        lead_data = await facebook_service.get_lead_data(lead_id)
        
        if not lead_data:
            logger.error(f"❌ Failed to fetch lead data from FB: {lead_id}")
            return
        
        # Parse field data
        field_data = lead_data.get("field_data", [])
        fields = facebook_service.parse_field_data(field_data)
        
        logger.debug(f"Parsed fields: {fields}")
        
        # Extract fields (use funnel mapping if exists)
        mapping = funnel.field_mapping or {}
        
        firstname = fields.get(mapping.get("firstname", "first_name"), "")
        lastname = fields.get(mapping.get("lastname", "last_name"), "")
        email = fields.get(mapping.get("email", "email"), "")
        phone = fields.get(mapping.get("phone", "phone_number"), "")
        
        if not all([firstname, lastname, email, phone]):
            logger.error(
                f"❌ Missing required fields: "
                f"firstname={bool(firstname)}, lastname={bool(lastname)}, "
                f"email={bool(email)}, phone={bool(phone)}"
            )
            return
        
        # Parse GEO from phone
        geo = parse_phone_country(phone)
        
        if not geo:
            logger.error(f"❌ Could not determine country from phone: {phone}")
            return
        
        # Get language
        lang = get_country_language(geo)
        
        # Determine OS from targeting (if adgroup_id provided)
        os = None
        if adgroup_id:
            targeting = await facebook_service.get_adgroup_targeting(adgroup_id)
            if targeting:
                os = facebook_service.extract_os_from_targeting(targeting)
        
        # Default to "Mobile" if can't determine
        if not os:
            os = "Mobile"
        
        logger.info(
            f"📊 Lead info: "
            f"geo={geo}, os={os}, lang={lang}, "
            f"email={email}, phone={phone}"
        )
        
        # Check if lead already exists
        existing = db.query(Lead).filter(
            Lead.fb_lead_id == lead_id
        ).first()
        
        if existing:
            logger.warning(f"⚠️ Lead already exists: {lead_id}")
            return
        
        # Create lead record
        lead = Lead(
            funnel_id=funnel.id,
            fb_lead_id=lead_id,
            fb_form_id=form_id,
            firstname=firstname,
            lastname=lastname,
            email=email,
            phone=phone,
            geo=geo,
            os=os,
            language=lang,
            status="pending"
        )
        
        db.add(lead)
        db.commit()
        db.refresh(lead)
        
        logger.success(f"✅ Lead created in DB: id={lead.id}")
        
        # Push to Redis queue
        lead_payload = {
            "lead_id": str(lead.id),
            "fb_lead_id": lead_id,
            "firstname": firstname,
            "lastname": lastname,
            "email": email,
            "phone": phone,
            "geo": geo,
            "os": os,
            "language": lang,
            "funnel_id": funnel.id,
            "funnel_name": funnel.offer_name,
            "funnel_url": funnel.funnel_url or funnel.offer_name,
            "referer_mask": funnel.referer_mask
        }
        
        success = await redis_queue.push_lead(
            buyer_id=fb_app.id,
            os=os,
            geo=geo,
            lead_data=lead_payload
        )
        
        if success:
            # Update lead status
            lead.status = "queued"
            db.commit()
            
            logger.success(
                f"✅ Lead pushed to Redis: "
                f"buyer={fb_app.id}, os={os}, geo={geo}"
            )
            
            # Update stats
            fb_app.total_leads += 1
            funnel.total_leads += 1
            db.commit()
            
            # Send Telegram notification
            await notify_fb_webhook(
                form_id=form_id,
                lead_id=str(lead.id),
                geo=geo,
                os=os
            )
        else:
            logger.error("❌ Failed to push lead to Redis")
            lead.status = "failed"
            db.commit()
        
    except Exception as e:
        logger.exception(f"Error processing leadgen event: {e}")
        raise
