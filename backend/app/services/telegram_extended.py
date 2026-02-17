"""
Extended Telegram Notifications
Додано notify_direct_send та інші
"""
import httpx
from loguru import logger
from typing import Optional


# Hardcoded credentials (from .env)
TELEGRAM_BOT_TOKEN = "8578200238:AAGWSCDVc7riudfU1fA2Q2qiJ3_5LHwT-gA"
TELEGRAM_CHAT_ID = "-5241533205"


async def send_telegram(message: str) -> bool:
    """Send message to Telegram"""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        }
        
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, json=payload)
            return response.status_code == 200
            
    except Exception as e:
        logger.error(f"Telegram error: {e}")
        return False


async def notify_direct_send(
    lead_id: str,
    geo: str,
    email: str,
    crm_lead_id: Optional[str] = None
):
    """
    Уведомление о Direct Send (лід відправлений після 15 хв без донора)
    """
    message = f"""
🚀 <b>Direct Send</b>

<b>Lead ID:</b> {lead_id}
<b>GEO:</b> {geo}
<b>Email:</b> {email}
<b>CRM Lead ID:</b> {crm_lead_id or 'N/A'}

⏰ <i>Отправлено автоматически после 15 мин ожидания донора</i>
"""
    
    await send_telegram(message.strip())
    logger.info(f"📱 Direct Send notification sent for lead {lead_id}")


async def notify_sms_filter_reject(
    lead_id: str,
    phone: str,
    geo: str
):
    """
    Уведомление об отклонении лида из-за SMS Filter
    """
    message = f"""
🚫 <b>SMS Filter Reject</b>

<b>Lead ID:</b> {lead_id}
<b>Phone:</b> {phone}
<b>GEO:</b> {geo}

❌ <i>Номер не подтвержден SMS в Facebook</i>
"""
    
    await send_telegram(message.strip())
    logger.info(f"📱 SMS Filter reject notification sent for {phone}")


async def notify_new_lead(
    lead_id: str,
    geo: str,
    email: str,
    phone: str,
    sms_verified: bool = False
):
    """
    Уведомление о новом лиде
    """
    sms_badge = "✅ Verified" if sms_verified else "⚠️ Not Verified"
    
    message = f"""
📩 <b>New Lead</b>

<b>Lead ID:</b> {lead_id}
<b>GEO:</b> {geo}
<b>Email:</b> {email}
<b>Phone:</b> {phone}
<b>SMS:</b> {sms_badge}

⏳ <i>Waiting for donor...</i>
"""
    
    await send_telegram(message.strip())


async def notify_success(
    lead_id: str,
    geo: str,
    funnel: str,
    autologin: bool = False,
    crm_lead_id: Optional[str] = None
):
    """
    Уведомление об успешной отправке
    """
    message = f"""
✅ <b>Success - Mirror Injection</b>

<b>Lead ID:</b> {lead_id}
<b>GEO:</b> {geo}
<b>Funnel:</b> {funnel}
<b>CRM Lead ID:</b> {crm_lead_id or 'N/A'}
<b>Autologin:</b> {'✅ Yes' if autologin else '❌ No'}

🎯 <i>Отправлено через браузер донора</i>
"""
    
    await send_telegram(message.strip())


async def notify_error(
    lead_id: str,
    geo: str,
    funnel: str,
    error_code: int,
    error_message: str,
    crm_response: str
):
    """
    Уведомление об ошибке
    """
    message = f"""
❌ <b>Error</b>

<b>Lead ID:</b> {lead_id}
<b>GEO:</b> {geo}
<b>Funnel:</b> {funnel}
<b>Error Code:</b> {error_code}
<b>Error:</b> {error_message}

<b>Response:</b>
<code>{crm_response[:200]}</code>
"""
    
    await send_telegram(message.strip())


async def notify_duplicate(
    lead_id: str,
    geo: str,
    phone: str
):
    """
    Уведомление о дубликате
    """
    message = f"""
🔄 <b>Duplicate Lead</b>

<b>Lead ID:</b> {lead_id}
<b>GEO:</b> {geo}
<b>Phone:</b> {phone}

⚠️ <i>Лид уже был отправлен ранее</i>
"""
    
    await send_telegram(message.strip())


async def notify_system_start():
    """
    Уведомление о старте системы
    """
    message = """
🟢 <b>System Started</b>

Lead Injector System is online!

✅ Backend ready
✅ Redis connected
✅ Database ready
"""
    
    await send_telegram(message.strip())


async def notify_system_error(error: str):
    """
    Уведомление о системной ошибке
    """
    message = f"""
🚨 <b>System Error</b>

<code>{error[:300]}</code>

⚠️ <i>Требуется внимание!</i>
"""
    
    await send_telegram(message.strip())
