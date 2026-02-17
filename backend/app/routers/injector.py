"""
Injector API v9.5 - with test_mode and manual_seed support
"""
from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict
from loguru import logger
import json, time, random
from datetime import datetime

from app.database import get_db
from app.models import FBApp, Funnel, Lead
from app.services.redis_queue import redis_queue
from app.services.crm_proxy import crm_proxy
from app.services.telegram import notify_success, notify_error

router = APIRouter()


class DonorInfo(BaseModel):
    ip: str = ""
    user_agent: str = ""
    timezone: str = ""
    language: str = ""
    geo: Optional[str] = None
    os: Optional[str] = None
    screen_width: Optional[int] = None
    screen_height: Optional[int] = None
    headers: Dict[str, str] = {}


class GetLeadRequest(BaseModel):
    buyer_id: int = 1
    stream_id: Optional[str] = "default"
    is_test_request: bool = False   # ← NEW: test_mode=1 sets this
    donor: DonorInfo


class SubmitLeadRequest(BaseModel):
    lead_id: str
    stream_id: Optional[str] = "default"
    is_test_request: bool = False   # ← NEW
    donor: DonorInfo
    mode: str = "passive"


@router.post("/get-lead")
async def get_lead(request: GetLeadRequest, req: Request, db: Session = Depends(get_db)):
    try:
        donor_ip = request.donor.ip or req.client.host
        donor_geo = request.donor.geo or "UA"
        donor_os = request.donor.os or "iOS"
        stream_id = request.stream_id or "default"
        is_test = request.is_test_request

        logger.info(f"📤 Get lead: stream={stream_id}, test={is_test}, ip={donor_ip}")

        # ─── ANTI-FLOOD (skip for test mode) ───
        if not is_test:
            cooldown_raw = await redis_queue.redis.get("injection_cooldown")
            if cooldown_raw:
                elapsed = time.time() - float(cooldown_raw)
                period = random.randint(60, 180)
                if elapsed < period:
                    remaining = int(period - elapsed)
                    logger.warning(f"🚫 Anti-flood: {remaining}s remaining")
                    # Save cooldown for dashboard
                    await redis_queue.redis.set("injection_cooldown_period", str(period))
                    return {"success": False, "message": "Cooldown active", "cooldown": remaining}

        # ─── PRIORITY: Manual Seed (for test mode) ───
        lead_data = None
        if is_test:
            seed_key = f"manual_seed:{stream_id}"
            seed_raw = await redis_queue.redis.lpop(seed_key)
            if seed_raw:
                lead_data = json.loads(seed_raw)
                logger.success(f"🌱 Using Manual Seed: {lead_data.get('lead_id')}")

        # ─── NORMAL QUEUE ───
        if not lead_data:
            # Try stream-specific queue first
            stream_key = f"lead:{stream_id}:{donor_os}:{donor_geo}"
            raw = await redis_queue.redis.lpop(stream_key)
            if raw:
                lead_data = json.loads(raw)
            else:
                # Fallback to generic queue
                generic_key = f"lead:1:{donor_os}:{donor_geo}"
                raw2 = await redis_queue.redis.lpop(generic_key)
                if raw2:
                    lead_data = json.loads(raw2)

        if not lead_data:
            return {"success": False, "message": "No leads available"}

        # ─── Get or create DB lead record ───
        lead_id_str = str(lead_data.get("lead_id", ""))
        lead = None

        if not lead_id_str.startswith("SEED_"):
            try:
                lead = db.query(Lead).filter(Lead.id == int(lead_id_str)).first()
            except:
                pass

        if lead:
            lead.status = "locked"
            lead.donor_ip = donor_ip
            lead.donor_user_agent = request.donor.user_agent
            lead.donor_timezone = request.donor.timezone
            lead.donor_language = request.donor.language
            db.commit()

        # ─── Set cooldown (skip for test) ───
        if not is_test:
            await redis_queue.redis.set("injection_cooldown", str(time.time()))

        logger.success(f"✅ Lead matched: {lead_data.get('email')} | test={is_test}")

        return {
            "success": True,
            "is_test": is_test,
            "lead": {
                "lead_id": lead_data.get("lead_id"),
                "firstname": lead_data.get("firstname"),
                "lastname": lead_data.get("lastname"),
                "email": lead_data.get("email"),
                "phone": lead_data.get("phone"),
                "language": lead_data.get("lang", "EN"),
                "manual_seed": lead_data.get("manual_seed", False)
            }
        }

    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/submit-lead")
async def submit_lead(request: SubmitLeadRequest, req: Request, db: Session = Depends(get_db)):
    try:
        donor_ip = request.donor.ip or req.client.host
        is_test = request.is_test_request
        lead_id_str = str(request.lead_id)

        logger.info(f"📨 Submit lead: {lead_id_str} | test={is_test} | mode={request.mode}")

        # Get funnel
        funnel = db.query(Funnel).first()
        if not funnel:
            raise HTTPException(status_code=404, detail="No funnel configured")

        # Get lead data from DB (if not a seed)
        lead = None
        lead_firstname, lead_lastname, lead_email, lead_phone = "", "", "", ""
        lead_geo, lead_lang = "UA", "EN"

        if not lead_id_str.startswith("SEED_"):
            try:
                lead = db.query(Lead).filter(Lead.id == int(lead_id_str)).first()
                if lead:
                    lead_firstname = lead.firstname
                    lead_lastname = lead.lastname
                    lead_email = lead.email
                    lead_phone = lead.phone
                    lead_geo = lead.geo
                    lead_lang = lead.language or "EN"
            except:
                pass

        # Call CRM
        crm_response = await crm_proxy.submit_lead(
            firstname=lead_firstname,
            lastname=lead_lastname,
            email=lead_email,
            phone=lead_phone,
            geo=lead_geo,
            funnel=funnel.offer_name,
            lang=lead_lang,
            donor_ip=donor_ip,
            donor_user_agent=request.donor.user_agent,
            donor_headers=request.donor.headers,
            click_id=None,
            referer_mask=funnel.referer_mask or ""
        )

        parsed = crm_proxy.parse_crm_response(crm_response)
        is_success = parsed.get("is_success", False)

        if lead:
            lead.status = "success" if is_success else "failed"
            lead.injection_mode = request.mode
            lead.donor_ip = donor_ip
            lead.donor_user_agent = request.donor.user_agent
            lead.crm_status = parsed.get("status")
            lead.crm_lead_id = parsed.get("crm_lead_id")
            lead.crm_autologin = parsed.get("autologin", False)
            lead.crm_autologin_link = parsed.get("autologin_link")
            lead.injection_timestamp = datetime.utcnow()
            db.commit()

        if is_success:
            logger.success(f"✅ CRM Accept: lead={lead_id_str}, crm_id={parsed.get('crm_lead_id')}")

        # For test mode: no autologin redirect
        autologin_link = None
        if is_success and not is_test:
            autologin_link = parsed.get("autologin_link")

        return {
            "success": is_success,
            "is_test": is_test,
            "autologin": is_success and not is_test and bool(autologin_link),
            "autologin_link": autologin_link,
            "crm_lead_id": parsed.get("crm_lead_id"),
            "error": parsed.get("error") if not is_success else None
        }

    except Exception as e:
        logger.exception(e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/submit-lead/beacon")
async def submit_lead_beacon(req: Request):
    """Handle sendBeacon requests (ghost mode)"""
    try:
        body = await req.body()
        data = json.loads(body)
        logger.info(f"👻 Ghost beacon: {data.get('lead_id')}")
        return {"success": True}
    except:
        return {"success": False}
