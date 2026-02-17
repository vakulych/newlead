"""
Injector API Router
Core endpoints for JS injector
"""
from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict, Any
from loguru import logger
import json

from app.database import get_db
from app.models import FBApp, Funnel, Lead
from app.services.redis_queue import redis_queue
from app.services.crm_proxy import crm_proxy
from app.services.telegram import (
    notify_success,
    notify_error,
    notify_duplicate,
    notify_donor_mismatch,
    notify_injection_start,
    notify_auto_pause
)
from app.utils.geo import parse_phone_country
from app.config import settings


router = APIRouter()


class DonorInfo(BaseModel):
    """Donor information from JS"""
    ip: str
    user_agent: str
    timezone: str
    language: str
    geo: Optional[str] = None
    os: Optional[str] = None
    screen_width: Optional[int] = None
    screen_height: Optional[int] = None
    
    # All headers for spoofing
    headers: Dict[str, str] = {}


class GetLeadRequest(BaseModel):
    """Request to get lead from queue"""
    buyer_id: int
    donor: DonorInfo


class SubmitLeadRequest(BaseModel):
    """Request to submit lead to CRM"""
    lead_id: str
    donor: DonorInfo
    mode: str  # 'passive' or 'ghost'


@router.post("/get-lead")
async def get_lead(
    request: GetLeadRequest,
    db: Session = Depends(get_db)
):
    """
    Get lead from Redis queue for injection
    
    JS injector calls this to get a lead matching donor's GEO/OS
    """
    try:
        # ANTI-FLOOD: Check cooldown (1-3 minutes between injections)
        from app.services.redis_queue import redis_queue
        
        cooldown_key = "injection_cooldown"
        last_injection = await redis_queue.redis.get(cooldown_key)
        
        if last_injection:
            import time
            time_since_last = time.time() - float(last_injection)
            
            # Random cooldown between 60-180 seconds (1-3 minutes)
            import random
            cooldown_period = random.randint(60, 180)
            
            if time_since_last < cooldown_period:
                logger.warning(
                    f"🚫 Anti-flood: cooldown active "
                    f"({int(cooldown_period - time_since_last)}s remaining)"
                )
                return {
                    "success": False,
                    "message": "Please wait before next request"
                }
        
        logger.info(
            f"📤 Get lead request: "
            f"buyer={request.buyer_id}, "
            f"donor_ip={request.donor.ip}, "
            f"donor_geo={request.donor.geo}, "
            f"donor_os={request.donor.os}"
        )
        
        # Validate buyer
        fb_app = db.query(FBApp).filter(
            FBApp.id == request.buyer_id,
            FBApp.is_active == True
        ).first()
        
        if not fb_app:
            raise HTTPException(status_code=404, detail="Buyer not found")
        
        # Determine donor GEO/OS
        donor_geo = request.donor.geo
        donor_os = request.donor.os or "Mobile"
        
        # Try to pop lead from queue
        lead_data = await redis_queue.pop_lead(
            buyer_id=request.buyer_id,
            os=donor_os,
            geo=donor_geo
        )
        
        if not lead_data:
            logger.info(
                f"📭 No leads in queue: "
                f"buyer={request.buyer_id}, os={donor_os}, geo={donor_geo}"
            )
            return {
                "success": False,
                "message": "No leads available"
            }
        
        # Validate lead GEO/OS match
        lead_geo = lead_data.get("geo")
        lead_os = lead_data.get("os")
        
        # Check mismatch
        if lead_geo != donor_geo or lead_os != donor_os:
            logger.warning(
                f"⚠️ Lead/Donor mismatch: "
                f"lead={lead_geo}/{lead_os}, donor={donor_geo}/{donor_os}"
            )
            
            # Return lead to queue
            await redis_queue.return_lead(
                buyer_id=request.buyer_id,
                os=lead_os,
                geo=lead_geo,
                lead_data=lead_data
            )
            
            # Notify
            await notify_donor_mismatch(
                lead_geo=lead_geo,
                donor_geo=donor_geo,
                lead_os=lead_os,
                donor_os=donor_os
            )
            
            return {
                "success": False,
                "message": "GEO/OS mismatch"
            }
        
        # Update lead in DB
        lead = db.query(Lead).filter(
            Lead.id == int(lead_data.get("lead_id"))
        ).first()
        
        if lead:
            lead.status = "locked"
            lead.donor_ip = request.donor.ip
            lead.donor_user_agent = request.donor.user_agent
            lead.donor_timezone = request.donor.timezone
            lead.donor_language = request.donor.language
            db.commit()
        
        logger.success(
            f"✅ Lead matched: "
            f"lead_id={lead_data.get('lead_id')}, "
            f"email={lead_data.get('email')}"
        )
        
        # Set cooldown timestamp (anti-flood)
        import time
        await redis_queue.redis.set("injection_cooldown", str(time.time()))
        
        # Return encrypted payload
        # (In production, encrypt sensitive data here)
        return {
            "success": True,
            "lead": {
                "lead_id": lead_data.get("lead_id"),
                "firstname": lead_data.get("firstname"),
                "lastname": lead_data.get("lastname"),
                "email": lead_data.get("email"),
                "phone": lead_data.get("phone"),
                "language": lead_data.get("language")
            }
        }
        
    except Exception as e:
        logger.exception(f"Error getting lead: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/submit-lead")
async def submit_lead(
    request: SubmitLeadRequest,
    db: Session = Depends(get_db)
):
    """
    Submit lead to CRM broker
    
    Called by JS after injection
    """
    try:
        logger.info(
            f"📨 Submit lead request: "
            f"lead_id={request.lead_id}, mode={request.mode}"
        )
        
        # Find lead
        lead = db.query(Lead).filter(
            Lead.id == int(request.lead_id)
        ).first()
        
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")
        
        # Check if already processed
        if lead.status in ["success", "failed"]:
            logger.warning(
                f"⚠️ Lead already processed: "
                f"id={lead.id}, status={lead.status}"
            )
            return {
                "success": False,
                "message": "Lead already processed"
            }
        
        # Get funnel
        funnel = db.query(Funnel).filter(
            Funnel.id == lead.funnel_id
        ).first()
        
        if not funnel:
            raise HTTPException(status_code=404, detail="Funnel not found")
        
        # Notify injection start
        await notify_injection_start(
            lead_id=request.lead_id,
            donor_ip=request.donor.ip,
            user_agent=request.donor.user_agent,
            mode=request.mode
        )
        
        # Submit to CRM via proxy
        crm_response = await crm_proxy.submit_lead(
            firstname=lead.firstname,
            lastname=lead.lastname,
            email=lead.email,
            phone=lead.phone,
            geo=lead.geo,
            funnel=funnel.funnel_url or funnel.offer_name,
            lang=lead.language or "EN",
            donor_ip=request.donor.ip,
            donor_user_agent=request.donor.user_agent,
            donor_headers=request.donor.headers,
            click_id=lead.click_id,
            s1=lead.s1,
            s2=lead.s2,
            s3=lead.s3,
            s4=lead.s4,
            referer_mask=funnel.referer_mask
        )
        
        # Parse response
        parsed = crm_proxy.parse_crm_response(crm_response)
        
        # Update lead
        lead.injection_mode = request.mode
        lead.crm_response_raw = crm_response
        
        if parsed.get("is_success"):
            # SUCCESS
            lead.status = "success"
            lead.crm_status = parsed.get("status")
            lead.crm_lead_id = parsed.get("crm_lead_id")
            lead.crm_autologin = parsed.get("autologin")
            lead.crm_autologin_link = parsed.get("autologin_link")
            lead.crm_error_code = 0
            
            # Update stats
            funnel.total_success += 1
            funnel.consecutive_rejects = 0  # Reset
            
            fb_app = db.query(FBApp).filter(FBApp.id == funnel.fb_app_id).first()
            if fb_app:
                fb_app.total_success += 1
            
            db.commit()
            
            logger.success(
                f"✅ Lead submitted successfully: "
                f"lead_id={lead.id}, crm_id={lead.crm_lead_id}"
            )
            
            # Notify success
            await notify_success(
                lead_id=str(lead.id),
                geo=lead.geo,
                funnel=funnel.offer_name,
                autologin=lead.crm_autologin,
                crm_lead_id=lead.crm_lead_id
            )
            
            # Send Keitaro postback
            from app.services.keitaro import send_keitaro_postback
            await send_keitaro_postback(
                click_id=lead.click_id,
                status="lead"
            )
            
            # Return autologin link if exists
            return {
                "success": True,
                "autologin": lead.crm_autologin,
                "autologin_link": lead.crm_autologin_link if lead.crm_autologin else None
            }
            
        elif parsed.get("is_duplicate"):
            # DUPLICATE
            lead.status = "failed"
            lead.crm_error_code = parsed.get("error_code")
            
            funnel.total_failed += 1
            funnel.consecutive_rejects += 1
            
            db.commit()
            
            logger.warning(f"🔄 Lead is duplicate: {lead.id}")
            
            # Notify
            await notify_duplicate(
                lead_id=str(lead.id),
                geo=lead.geo,
                phone=lead.phone
            )
            
            # Check auto-pause
            await check_auto_pause(funnel, db)
            
            return {
                "success": False,
                "error": "duplicate"
            }
            
        else:
            # ERROR
            lead.status = "failed"
            lead.crm_error_code = parsed.get("error_code", 999)
            
            funnel.total_failed += 1
            funnel.consecutive_rejects += 1
            
            db.commit()
            
            logger.error(
                f"❌ CRM rejected lead: "
                f"lead_id={lead.id}, error={parsed.get('error_code')}"
            )
            
            # Notify
            await notify_error(
                lead_id=str(lead.id),
                geo=lead.geo,
                funnel=funnel.offer_name,
                error_code=parsed.get("error_code", 999),
                error_message=parsed.get("error", "Unknown error"),
                crm_response=str(crm_response.get("raw_response", ""))[:500]
            )
            
            # Check auto-pause
            await check_auto_pause(funnel, db)
            
            return {
                "success": False,
                "error": "crm_rejected",
                "error_code": parsed.get("error_code")
            }
        
    except Exception as e:
        logger.exception(f"Error submitting lead: {e}")
        
        # Mark lead as failed
        try:
            lead = db.query(Lead).filter(Lead.id == int(request.lead_id)).first()
            if lead:
                lead.status = "failed"
                db.commit()
        except:
            pass
        
        raise HTTPException(status_code=500, detail=str(e))


async def check_auto_pause(funnel: Funnel, db: Session):
    """
    Check if funnel should be auto-paused
    
    Args:
        funnel: Funnel instance
        db: Database session
    """
    try:
        if not funnel.auto_pause_enabled:
            return
        
        # Check consecutive rejects
        if funnel.consecutive_rejects >= funnel.reject_threshold:
            logger.warning(
                f"⚠️ Auto-pause triggered (consecutive): "
                f"funnel={funnel.offer_name}, "
                f"rejects={funnel.consecutive_rejects}"
            )
            
            funnel.is_paused = True
            funnel.pause_reason = (
                f"Auto-paused: {funnel.consecutive_rejects} consecutive rejects"
            )
            db.commit()
            
            await notify_auto_pause(
                funnel=funnel.offer_name,
                reason="Consecutive rejects",
                reject_rate=0,
                consecutive_rejects=funnel.consecutive_rejects
            )
            
            return
        
        # Check reject rate
        if funnel.total_leads >= 10:  # Min 10 leads to calculate rate
            reject_rate = funnel.total_failed / funnel.total_leads
            
            if reject_rate >= funnel.reject_rate_threshold:
                logger.warning(
                    f"⚠️ Auto-pause triggered (rate): "
                    f"funnel={funnel.offer_name}, "
                    f"rate={reject_rate:.2%}"
                )
                
                funnel.is_paused = True
                funnel.pause_reason = (
                    f"Auto-paused: {reject_rate:.2%} reject rate"
                )
                db.commit()
                
                await notify_auto_pause(
                    funnel=funnel.offer_name,
                    reason="High reject rate",
                    reject_rate=reject_rate,
                    consecutive_rejects=funnel.consecutive_rejects
                )
        
    except Exception as e:
        logger.error(f"Error checking auto-pause: {e}")
