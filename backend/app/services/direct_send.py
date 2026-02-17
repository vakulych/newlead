"""
Direct Send Service
Автоматична відправка лідів після 15 хвилин очікування донора
"""
import asyncio
from datetime import datetime, timedelta
from loguru import logger
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Lead, Funnel
from app.services.crm_proxy import crm_proxy
from app.services.telegram import notify_direct_send


# Timeout для Direct Send (15 хвилин)
DIRECT_SEND_TIMEOUT = 900  # 15 * 60 секунд


async def check_and_send_expired_leads():
    """
    Перевірити всі pending ліди і відправити ті, що чекають > 15 хв
    
    Ця функція має запускатись в background task кожну хвилину
    """
    db = SessionLocal()
    
    try:
        # Знайти всі pending ліди старіші за 15 хвилин
        timeout_threshold = datetime.utcnow() - timedelta(seconds=DIRECT_SEND_TIMEOUT)
        
        expired_leads = db.query(Lead).filter(
            Lead.status == "pending",
            Lead.created_at < timeout_threshold
        ).all()
        
        if not expired_leads:
            return
        
        logger.info(f"⏰ Found {len(expired_leads)} expired leads for Direct Send")
        
        for lead in expired_leads:
            try:
                await send_lead_direct(lead, db)
            except Exception as e:
                logger.exception(f"Error sending direct lead {lead.id}: {e}")
        
    except Exception as e:
        logger.exception(f"Error in check_and_send_expired_leads: {e}")
    finally:
        db.close()


async def send_lead_direct(lead: Lead, db: Session):
    """
    Відправити лід напряму в CRM (без донора)
    
    Args:
        lead: Lead object
        db: Database session
    """
    try:
        logger.info(
            f"📤 Direct Send: lead_id={lead.id}, "
            f"waited={datetime.utcnow() - lead.created_at}"
        )
        
        # Get funnel for settings
        funnel = db.query(Funnel).filter(Funnel.id == lead.funnel_id).first()
        
        if not funnel:
            logger.error(f"Funnel not found for lead {lead.id}")
            return
        
        # Відправити в CRM
        # Використовуємо IP сервера, бо донора немає
        crm_response = await crm_proxy.submit_lead(
            firstname=lead.firstname,
            lastname=lead.lastname,
            email=lead.email,
            phone=lead.phone,
            geo=lead.geo,
            funnel=funnel.offer_name,
            lang=lead.language or "EN",
            donor_ip="DIRECT",  # Маркер що це direct send
            donor_user_agent="Direct Send (No Donor)",
            donor_headers={},
            click_id=lead.click_id,
            referer_mask=funnel.referer_mask
        )
        
        # Parse response
        parsed = crm_proxy.parse_crm_response(crm_response)
        
        # Update lead
        lead.status = "success" if parsed.get("is_success") else "failed"
        lead.injection_mode = "direct"  # Помітка що це direct send
        lead.crm_status = parsed.get("status")
        lead.crm_lead_id = parsed.get("crm_lead_id")
        lead.crm_autologin = parsed.get("autologin", False)
        lead.crm_autologin_link = parsed.get("autologin_link")
        lead.crm_error_code = parsed.get("error_code")
        lead.processed_at = datetime.utcnow()
        
        db.commit()
        
        if parsed.get("is_success"):
            logger.success(
                f"✅ Direct Send SUCCESS: lead_id={lead.id}, "
                f"crm_lead_id={parsed.get('crm_lead_id')}"
            )
            
            # Notify Telegram
            await notify_direct_send(
                lead_id=str(lead.id),
                geo=lead.geo,
                email=lead.email,
                crm_lead_id=parsed.get("crm_lead_id")
            )
        else:
            logger.error(
                f"❌ Direct Send FAILED: lead_id={lead.id}, "
                f"error={parsed.get('error')}"
            )
        
    except Exception as e:
        logger.exception(f"Error in send_lead_direct: {e}")
        lead.status = "failed"
        lead.injection_mode = "direct"
        db.commit()


# Background task runner
async def start_direct_send_worker():
    """
    Запустити worker для Direct Send
    Перевіряє expired leads кожну хвилину
    """
    logger.info("🚀 Starting Direct Send Worker")
    
    while True:
        try:
            await check_and_send_expired_leads()
        except Exception as e:
            logger.exception(f"Error in Direct Send Worker: {e}")
        
        # Почекати 1 хвилину
        await asyncio.sleep(60)
