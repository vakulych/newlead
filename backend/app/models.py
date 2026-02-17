"""
Database models
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, Float, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class FBApp(Base):
    """Facebook Application"""
    __tablename__ = "fb_apps"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)  # Internal name (buyer name, campaign, etc)
    app_id = Column(String(100), nullable=False, unique=True)
    app_secret = Column(String(255), nullable=False)
    access_token = Column(Text, nullable=False)
    verify_token = Column(String(255), nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True)
    token_expires_at = Column(DateTime, nullable=True)
    
    # Unique webhook URL hash
    webhook_hash = Column(String(64), unique=True, nullable=False)  # Unique URL identifier
    
    # Stats
    total_leads = Column(Integer, default=0)
    total_success = Column(Integer, default=0)
    total_failed = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    funnels = relationship("Funnel", back_populates="fb_app")


class Funnel(Base):
    """Marketing Funnel Configuration"""
    __tablename__ = "funnels"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # FB App relationship
    fb_app_id = Column(Integer, ForeignKey("fb_apps.id"), nullable=False)
    
    # Facebook Form
    form_id = Column(String(100), nullable=False)
    form_name = Column(String(255), nullable=True)
    
    # Offer/Campaign info
    offer_name = Column(String(255), nullable=False)  # Source name for CRM
    funnel_url = Column(String(500), nullable=True)  # URL to report to CRM
    
    # CRM Field Mapping (JSON)
    # Example: {"firstname": "first_name", "lastname": "last_name", ...}
    field_mapping = Column(JSON, nullable=True)
    
    # Referer mask (what to show in Referer header)
    referer_mask = Column(String(255), nullable=True)
    
    # Language
    default_language = Column(String(10), default="EN")
    
    # Auto-Pause settings
    auto_pause_enabled = Column(Boolean, default=True)
    reject_threshold = Column(Integer, default=5)  # Consecutive rejects
    reject_rate_threshold = Column(Float, default=0.20)  # 20%
    
    # Status
    is_active = Column(Boolean, default=True)
    is_paused = Column(Boolean, default=False)
    pause_reason = Column(Text, nullable=True)
    
    # Stats
    total_leads = Column(Integer, default=0)
    total_success = Column(Integer, default=0)
    total_failed = Column(Integer, default=0)
    consecutive_rejects = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    fb_app = relationship("FBApp", back_populates="funnels")
    leads = relationship("Lead", back_populates="funnel")


class Lead(Base):
    """Lead record"""
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Funnel relationship
    funnel_id = Column(Integer, ForeignKey("funnels.id"), nullable=False)
    
    # Facebook data
    fb_lead_id = Column(String(100), unique=True, nullable=False)
    fb_form_id = Column(String(100), nullable=False)
    
    # Lead data
    firstname = Column(String(100), nullable=False)
    lastname = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=False)
    
    # Geo & Device
    geo = Column(String(10), nullable=False)  # Country code
    os = Column(String(20), nullable=True)  # iOS/Android
    platform = Column(String(50), nullable=True)  # From FB targeting
    language = Column(String(10), nullable=True)
    
    # Donor data (filled on injection)
    donor_ip = Column(String(50), nullable=True)
    donor_user_agent = Column(Text, nullable=True)
    donor_timezone = Column(String(100), nullable=True)
    donor_language = Column(String(10), nullable=True)
    
    # Status
    status = Column(String(50), default="pending")  
    # pending, queued, locked, injected, success, failed, bypassed
    
    # Injection details
    injection_mode = Column(String(20), nullable=True)  # passive/ghost/organic
    injection_timestamp = Column(DateTime, nullable=True)
    
    # CRM Response
    crm_status = Column(Integer, nullable=True)
    crm_lead_id = Column(String(100), nullable=True)
    crm_autologin = Column(Boolean, nullable=True)
    crm_autologin_link = Column(Text, nullable=True)
    crm_error_code = Column(Integer, nullable=True)
    crm_response_raw = Column(JSON, nullable=True)
    
    # Tracking
    click_id = Column(String(255), nullable=True)  # For postback
    s1 = Column(String(255), nullable=True)
    s2 = Column(String(255), nullable=True)
    s3 = Column(String(255), nullable=True)
    s4 = Column(String(255), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    funnel = relationship("Funnel", back_populates="leads")


class SystemLog(Base):
    """System logs for debugging"""
    __tablename__ = "system_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(20), nullable=False)  # INFO, WARNING, ERROR
    module = Column(String(100), nullable=False)
    message = Column(Text, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
