"""
SMS Filter Service
Перевірка що телефон підтверджений в Facebook
"""
from loguru import logger
from typing import Optional


async def check_sms_verified(phone: str, fb_data: dict) -> bool:
    """
    Перевірити чи телефон підтверджений SMS в Facebook
    
    Args:
        phone: Номер телефону
        fb_data: Дані з Facebook leadgen API
        
    Returns:
        True якщо підтверджений, False якщо ні
    """
    try:
        # Facebook повертає is_verified для підтверджених номерів
        # Шукаємо в field_data
        field_data = fb_data.get("field_data", [])
        
        for field in field_data:
            name = field.get("name", "").lower()
            
            # Якщо це поле телефону
            if "phone" in name:
                # Перевіряємо is_verified
                is_verified = field.get("is_verified", False)
                
                logger.info(
                    f"📱 SMS Check: phone={phone}, "
                    f"verified={is_verified}"
                )
                
                return is_verified
        
        # Якщо поле не знайдено - вважаємо НЕ підтверджений
        logger.warning(f"⚠️ Phone field not found in FB data for {phone}")
        return False
        
    except Exception as e:
        logger.exception(f"Error checking SMS verification: {e}")
        # В разі помилки - пропускаємо (безпечніше)
        return True


def should_accept_lead(lead_data: dict, sms_filter_enabled: bool) -> bool:
    """
    Вирішити чи приймати лід
    
    Args:
        lead_data: Дані ліда
        sms_filter_enabled: Чи включений SMS фільтр
        
    Returns:
        True якщо приймати, False якщо відхилити
    """
    try:
        # Якщо фільтр вимкнений - приймаємо всіх
        if not sms_filter_enabled:
            logger.info("✅ SMS Filter disabled - accepting lead")
            return True
        
        # Якщо фільтр включений - перевіряємо
        is_verified = lead_data.get("phone_verified", False)
        
        if is_verified:
            logger.success(f"✅ Lead accepted: phone verified")
            return True
        else:
            logger.warning(f"❌ Lead rejected: phone NOT verified (SMS Filter ON)")
            return False
            
    except Exception as e:
        logger.exception(f"Error in should_accept_lead: {e}")
        # В разі помилки - приймаємо (безпечніше)
        return True
