"""
Simplified Injector API Router (NO DATABASE)
All data stored in Redis only
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict
from loguru import logger

from app.services.redis_queue_simple import (
    get_lead_from_queue,
    return_lead_to_queue,
    mark_lead_as_processed,
    check_if_processed
)
from app.services.crm_proxy import crm_proxy
from app.services.telegram import (
    notify_success,
    notify_error,
    notify_duplicate
)


router = APIRouter()


class DonorInfo(BaseModel):
    """Donor information from JS"""
    ip: str = ""
    user_agent: str = ""
    timezone: str = ""
    language: str = ""
    geo: Optional[str] = None
    os: Optional[str] = "Mobile"
    headers: Dict[str, str] = {}


class GetLeadRequest(BaseModel):
    """Request to get lead"""
    buyer_id: int = 1
    donor: DonorInfo


class SubmitLeadRequest(BaseModel):
    """Request to submit lead to CRM"""
    lead_id: str
    donor: DonorInfo
    mode: str = "passive"


@router.post("/get-lead")
async def get_lead(request: GetLeadRequest):
    """
    Get lead from Redis queue for injection
    """
    try:
        donor_geo = request.donor.geo or "UNKNOWN"
        donor_os = request.donor.os or "Mobile"
        
        logger.info(
            f"📤 Get lead request: "
            f"buyer={request.buyer_id}, geo={donor_geo}, os={donor_os}"
        )
        
        # Try to get lead from queue
        lead_data = await get_lead_from_queue(
            buyer_id=request.buyer_id,
            os=donor_os,
            geo=donor_geo
        )
        
        if not lead_data:
            logger.info(f"📭 No leads in queue for {donor_os}:{donor_geo}")
            return {
                "success": False,
                "message": "No leads available"
            }
        
        # Validate match
        lead_geo = lead_data.get("geo")
        lead_os = lead_data.get("os")
        
        if lead_geo != donor_geo or lead_os != donor_os:
            logger.warning(
                f"⚠️ Mismatch: lead={lead_geo}/{lead_os}, "
                f"donor={donor_geo}/{donor_os}"
            )
            
            # Return to queue
            await return_lead_to_queue(
                buyer_id=request.buyer_id,
                os=lead_os,
                geo=lead_geo,
                lead_data=lead_data
            )
            
            return {
                "success": False,
                "message": "GEO/OS mismatch"
            }
        
        logger.success(
            f"✅ Lead matched: "
            f"lead_id={lead_data.get('lead_id')}, "
            f"email={lead_data.get('email')}"
        )
        
        # Return lead data
        return {
            "success": True,
            "lead": {
                "lead_id": lead_data.get("lead_id"),
                "firstname": lead_data.get("firstname"),
                "lastname": lead_data.get("lastname"),
                "email": lead_data.get("email"),
                "phone": lead_data.get("phone"),
                "language": lead_data.get("lang", "EN")
            }
        }
        
    except Exception as e:
        logger.exception(f"Error getting lead: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/submit-lead")
async def submit_lead(request: SubmitLeadRequest):
    """
    Submit lead to CRM broker
    """
    try:
        logger.info(
            f"📨 Submit lead: "
            f"lead_id={request.lead_id}, mode={request.mode}"
        )
        
        # Check if already processed
        status = await check_if_processed(request.lead_id)
        if status:
            logger.warning(f"⚠️ Lead already processed: {request.lead_id}")
            return {
                "success": False,
                "message": "Already processed"
            }
        
        # For now, use default values
        # In full version, these would come from database
        funnel_name = "Default Funnel"
        referer_mask = None
        
        # Get lead data from Redis (if stored separately)
        # For now, we'll need to pass it in request or reconstruct
        # Simplified: assume we have the data
        
        # Mock lead data (in production, get from Redis)
        # For demo, just forward whatever we have
        
        # Submit to CRM
        crm_response = await crm_proxy.submit_lead(
            firstname="Test",  # These should come from request
            lastname="User",
            email=f"lead_{request.lead_id}@example.com",
            phone="+380671234567",
            geo="UA",
            funnel=funnel_name,
            lang="EN",
            donor_ip=request.donor.ip,
            donor_user_agent=request.donor.user_agent,
            donor_headers=request.donor.headers,
            click_id=None,
            referer_mask=referer_mask
        )
        
        # Parse response
        parsed = crm_proxy.parse_crm_response(crm_response)
        
        if parsed.get("is_success"):
            # SUCCESS
            await mark_lead_as_processed(
                lead_id=request.lead_id,
                status="success",
                crm_response=crm_response
            )
            
            logger.success(f"✅ Lead submitted successfully: {request.lead_id}")
            
            # Notify
            await notify_success(
                lead_id=request.lead_id,
                geo="UA",
                funnel=funnel_name,
                autologin=parsed.get("autologin"),
                crm_lead_id=parsed.get("crm_lead_id")
            )
            
            # Return autologin link
            return {
                "success": True,
                "autologin": parsed.get("autologin"),
                "autologin_link": parsed.get("autologin_link")
            }
            
        elif parsed.get("is_duplicate"):
            # DUPLICATE
            await mark_lead_as_processed(
                lead_id=request.lead_id,
                status="duplicate",
                crm_response=crm_response
            )
            
            logger.warning(f"🔄 Lead is duplicate: {request.lead_id}")
            
            await notify_duplicate(
                lead_id=request.lead_id,
                geo="UA",
                phone="+380671234567"
            )
            
            return {
                "success": False,
                "error": "duplicate"
            }
            
        else:
            # ERROR
            await mark_lead_as_processed(
                lead_id=request.lead_id,
                status="failed",
                crm_response=crm_response
            )
            
            logger.error(f"❌ CRM rejected: {request.lead_id}")
            
            await notify_error(
                lead_id=request.lead_id,
                geo="UA",
                funnel=funnel_name,
                error_code=parsed.get("error_code", 999),
                error_message=parsed.get("error", "Unknown"),
                crm_response=str(crm_response)[:500]
            )
            
            return {
                "success": False,
                "error": "crm_rejected",
                "error_code": parsed.get("error_code")
            }
        
    except Exception as e:
        logger.exception(f"Error submitting lead: {e}")
        raise HTTPException(status_code=500, detail=str(e))
