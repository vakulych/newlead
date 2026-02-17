"""
Telegram Notification Service
"""
import httpx
from loguru import logger
from app.config import settings, TELEGRAM_MESSAGES
from typing import Optional


async def send_telegram_message(
    message: str,
    parse_mode: str = "HTML",
    disable_web_page_preview: bool = True
) -> bool:
    """
    Send message to Telegram
    
    Args:
        message: Message text
        parse_mode: Parse mode (HTML/Markdown)
        disable_web_page_preview: Disable link previews
    
    Returns:
        bool: Success status
    """
    try:
        url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
        
        payload = {
            "chat_id": settings.TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": parse_mode,
            "disable_web_page_preview": disable_web_page_preview
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                logger.debug(f"📱 Telegram message sent successfully")
                return True
            else:
                logger.error(
                    f"📱 Telegram API error: "
                    f"status={response.status_code}, "
                    f"response={response.text}"
                )
                return False
                
    except Exception as e:
        logger.error(f"📱 Failed to send Telegram message: {e}")
        return False


async def notify_success(
    lead_id: str,
    geo: str,
    funnel: str,
    autologin: bool,
    crm_lead_id: str
):
    """Notify about successful lead"""
    message = TELEGRAM_MESSAGES["success"].format(
        lead_id=lead_id,
        geo=geo,
        funnel=funnel,
        autologin="✅ Yes" if autologin else "❌ No",
        crm_lead_id=crm_lead_id
    )
    await send_telegram_message(message)


async def notify_error(
    lead_id: str,
    geo: str,
    funnel: str,
    error_code: int,
    error_message: str,
    crm_response: str
):
    """Notify about error"""
    message = TELEGRAM_MESSAGES["error"].format(
        lead_id=lead_id,
        geo=geo,
        funnel=funnel,
        error_code=error_code,
        error_message=error_message,
        crm_response=crm_response[:500]  # Truncate
    )
    await send_telegram_message(message)


async def notify_duplicate(
    lead_id: str,
    geo: str,
    phone: str
):
    """Notify about duplicate lead"""
    message = TELEGRAM_MESSAGES["duplicate"].format(
        lead_id=lead_id,
        geo=geo,
        phone=phone
    )
    await send_telegram_message(message)


async def notify_auto_pause(
    funnel: str,
    reason: str,
    reject_rate: float,
    consecutive_rejects: int
):
    """Notify about auto-pause trigger"""
    message = TELEGRAM_MESSAGES["auto_pause"].format(
        funnel=funnel,
        reason=reason,
        reject_rate=round(reject_rate * 100, 2),
        consecutive_rejects=consecutive_rejects
    )
    await send_telegram_message(message)


async def notify_fb_webhook(
    form_id: str,
    lead_id: str,
    geo: str,
    os: str
):
    """Notify about new lead from Facebook"""
    message = TELEGRAM_MESSAGES["fb_webhook"].format(
        form_id=form_id,
        lead_id=lead_id,
        geo=geo,
        os=os
    )
    await send_telegram_message(message)


async def notify_donor_mismatch(
    lead_geo: str,
    donor_geo: str,
    lead_os: str,
    donor_os: str
):
    """Notify about donor mismatch"""
    message = TELEGRAM_MESSAGES["donor_mismatch"].format(
        lead_geo=lead_geo,
        donor_geo=donor_geo,
        lead_os=lead_os,
        donor_os=donor_os
    )
    await send_telegram_message(message)


async def notify_injection_start(
    lead_id: str,
    donor_ip: str,
    user_agent: str,
    mode: str
):
    """Notify about injection start"""
    message = TELEGRAM_MESSAGES["injection_start"].format(
        lead_id=lead_id,
        donor_ip=donor_ip,
        user_agent=user_agent[:100],  # Truncate
        mode=mode
    )
    await send_telegram_message(message)
