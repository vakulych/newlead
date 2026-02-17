"""
Configuration module for Lead Injector System
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # App Info
    APP_NAME: str = "Lead Injector System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str
    
    # Redis
    REDIS_URL: str
    
    # Facebook
    FB_APP_ID: str
    FB_APP_SECRET: str
    FB_ACCESS_TOKEN: str
    FB_VERIFY_TOKEN: str
    FB_GRAPH_API_VERSION: str = "v18.0"
    FB_GRAPH_API_URL: str = "https://graph.facebook.com"
    
    # CRM Broker
    CRM_API_URL: str = "https://traffic-karat.online/api/get-form"
    CRM_API_KEY: str
    
    # Telegram
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_CHAT_ID: str
    
    # Security
    SECRET_KEY: str
    ENCRYPTION_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Redis Keys Prefixes
    REDIS_LEAD_PREFIX: str = "lead"
    REDIS_LOCK_PREFIX: str = "lock"
    REDIS_SESSION_PREFIX: str = "session"
    
    # Lead Settings
    LEAD_TTL_SECONDS: int = 1800  # 30 minutes
    LEAD_LOCK_TTL_SECONDS: int = 60  # 1 minute
    
    # Injection Settings
    PASSIVE_TIMEOUT_SECONDS: int = 15  # Time before passive injection
    MAX_RETRY_ATTEMPTS: int = 3
    
    # Auto-Pause Settings
    AUTO_PAUSE_REJECT_THRESHOLD: int = 5  # Consecutive rejects before pause
    AUTO_PAUSE_REJECT_RATE: float = 0.20  # 20% reject rate
    
    # Keitaro (optional)
    KEITARO_URL: Optional[str] = None
    KEITARO_API_TOKEN: Optional[str] = None
    
    # IP Quality Score (optional, for future)
    IPQS_API_KEY: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


# Telegram message templates
TELEGRAM_MESSAGES = {
    "success": "✅ <b>SUCCESS</b>\n\n"
               "Lead ID: {lead_id}\n"
               "GEO: {geo}\n"
               "Funnel: {funnel}\n"
               "Status: Registered\n"
               "Autologin: {autologin}\n"
               "CRM Lead ID: {crm_lead_id}",
    
    "error": "❌ <b>ERROR</b>\n\n"
             "Lead ID: {lead_id}\n"
             "GEO: {geo}\n"
             "Funnel: {funnel}\n"
             "Error Code: {error_code}\n"
             "Error: {error_message}\n"
             "CRM Response: {crm_response}",
    
    "duplicate": "🔄 <b>DUPLICATE</b>\n\n"
                 "Lead ID: {lead_id}\n"
                 "GEO: {geo}\n"
                 "Phone: {phone}\n"
                 "Reason: Already exists in CRM",
    
    "auto_pause": "⚠️ <b>AUTO-PAUSE TRIGGERED</b>\n\n"
                  "Funnel: {funnel}\n"
                  "Reason: {reason}\n"
                  "Reject Rate: {reject_rate}%\n"
                  "Consecutive Rejects: {consecutive_rejects}\n"
                  "Action: Campaign PAUSED",
    
    "fb_webhook": "📥 <b>NEW LEAD FROM FACEBOOK</b>\n\n"
                  "Form ID: {form_id}\n"
                  "Lead ID: {lead_id}\n"
                  "GEO: {geo}\n"
                  "OS: {os}\n"
                  "Status: Queued in Redis",
    
    "donor_mismatch": "⚠️ <b>DONOR MISMATCH</b>\n\n"
                      "Lead GEO: {lead_geo}\n"
                      "Donor GEO: {donor_geo}\n"
                      "Lead OS: {lead_os}\n"
                      "Donor OS: {donor_os}\n"
                      "Action: Lead returned to queue",
    
    "injection_start": "🔄 <b>INJECTION STARTED</b>\n\n"
                       "Lead ID: {lead_id}\n"
                       "Donor IP: {donor_ip}\n"
                       "User-Agent: {user_agent}\n"
                       "Mode: {mode}",  # passive/ghost
}
