"""
Admin Panel Router
Basic CRUD for FB Apps and Funnels
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import hashlib
import secrets

from app.database import get_db
from app.models import FBApp, Funnel, Lead
from app.services.redis_queue import redis_queue
from loguru import logger


router = APIRouter()


# Pydantic models
class FBAppCreate(BaseModel):
    name: str
    app_id: str
    app_secret: str
    access_token: str
    verify_token: str


class FBAppResponse(BaseModel):
    id: int
    name: str
    app_id: str
    is_active: bool
    webhook_url: str
    total_leads: int
    total_success: int
    total_failed: int
    
    class Config:
        from_attributes = True


class FunnelCreate(BaseModel):
    fb_app_id: int
    form_id: str
    offer_name: str
    funnel_url: Optional[str] = None
    referer_mask: Optional[str] = None
    default_language: str = "EN"


class FunnelResponse(BaseModel):
    id: int
    form_id: str
    offer_name: str
    is_active: bool
    is_paused: bool
    total_leads: int
    total_success: int
    total_failed: int
    consecutive_rejects: int
    
    class Config:
        from_attributes = True


# FB Apps endpoints
@router.post("/fb-apps", response_model=FBAppResponse)
async def create_fb_app(
    app: FBAppCreate,
    db: Session = Depends(get_db)
):
    """Create new FB App"""
    
    # Check if app_id already exists
    existing = db.query(FBApp).filter(FBApp.app_id == app.app_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="App ID already exists")
    
    # Generate unique webhook hash
    webhook_hash = hashlib.sha256(
        f"{app.app_id}{secrets.token_hex(8)}".encode()
    ).hexdigest()[:16]
    
    # Create app
    fb_app = FBApp(
        name=app.name,
        app_id=app.app_id,
        app_secret=app.app_secret,
        access_token=app.access_token,
        verify_token=app.verify_token,
        webhook_hash=webhook_hash
    )
    
    db.add(fb_app)
    db.commit()
    db.refresh(fb_app)
    
    logger.info(f"✅ Created FB App: {fb_app.name} (id={fb_app.id})")
    
    # Build webhook URL
    # In production, use your domain
    webhook_url = f"http://81.90.30.84/webhook/fb/{webhook_hash}"
    
    return {
        **fb_app.__dict__,
        "webhook_url": webhook_url
    }


@router.get("/fb-apps", response_model=List[FBAppResponse])
async def list_fb_apps(
    db: Session = Depends(get_db)
):
    """List all FB Apps"""
    apps = db.query(FBApp).all()
    
    result = []
    for app in apps:
        webhook_url = f"http://81.90.30.84/webhook/fb/{app.webhook_hash}"
        result.append({
            **app.__dict__,
            "webhook_url": webhook_url
        })
    
    return result


@router.get("/fb-apps/{app_id}", response_model=FBAppResponse)
async def get_fb_app(
    app_id: int,
    db: Session = Depends(get_db)
):
    """Get FB App by ID"""
    app = db.query(FBApp).filter(FBApp.id == app_id).first()
    
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    
    webhook_url = f"http://81.90.30.84/webhook/fb/{app.webhook_hash}"
    
    return {
        **app.__dict__,
        "webhook_url": webhook_url
    }


# Funnels endpoints
@router.post("/funnels", response_model=FunnelResponse)
async def create_funnel(
    funnel: FunnelCreate,
    db: Session = Depends(get_db)
):
    """Create new Funnel"""
    
    # Check if FB App exists
    fb_app = db.query(FBApp).filter(FBApp.id == funnel.fb_app_id).first()
    if not fb_app:
        raise HTTPException(status_code=404, detail="FB App not found")
    
    # Create funnel
    new_funnel = Funnel(
        fb_app_id=funnel.fb_app_id,
        form_id=funnel.form_id,
        offer_name=funnel.offer_name,
        funnel_url=funnel.funnel_url,
        referer_mask=funnel.referer_mask,
        default_language=funnel.default_language
    )
    
    db.add(new_funnel)
    db.commit()
    db.refresh(new_funnel)
    
    logger.info(f"✅ Created Funnel: {new_funnel.offer_name} (id={new_funnel.id})")
    
    return new_funnel


@router.get("/funnels", response_model=List[FunnelResponse])
async def list_funnels(
    db: Session = Depends(get_db)
):
    """List all Funnels"""
    funnels = db.query(Funnel).all()
    return funnels


@router.get("/funnels/{funnel_id}", response_model=FunnelResponse)
async def get_funnel(
    funnel_id: int,
    db: Session = Depends(get_db)
):
    """Get Funnel by ID"""
    funnel = db.query(Funnel).filter(Funnel.id == funnel_id).first()
    
    if not funnel:
        raise HTTPException(status_code=404, detail="Funnel not found")
    
    return funnel


@router.patch("/funnels/{funnel_id}/pause")
async def pause_funnel(
    funnel_id: int,
    paused: bool,
    db: Session = Depends(get_db)
):
    """Pause/Unpause funnel"""
    funnel = db.query(Funnel).filter(Funnel.id == funnel_id).first()
    
    if not funnel:
        raise HTTPException(status_code=404, detail="Funnel not found")
    
    funnel.is_paused = paused
    if not paused:
        funnel.consecutive_rejects = 0
        funnel.pause_reason = None
    
    db.commit()
    
    logger.info(f"{'⏸️' if paused else '▶️'} Funnel {funnel.offer_name} {'paused' if paused else 'resumed'}")
    
    return {"success": True, "paused": paused}


# Leads endpoints
@router.get("/leads")
async def list_leads(
    limit: int = 100,
    offset: int = 0,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List leads with pagination"""
    query = db.query(Lead)
    
    if status:
        query = query.filter(Lead.status == status)
    
    query = query.order_by(Lead.created_at.desc())
    query = query.offset(offset).limit(limit)
    
    leads = query.all()
    
    return {
        "leads": [
            {
                "id": lead.id,
                "fb_lead_id": lead.fb_lead_id,
                "email": lead.email,
                "phone": lead.phone,
                "geo": lead.geo,
                "os": lead.os,
                "status": lead.status,
                "crm_lead_id": lead.crm_lead_id,
                "created_at": lead.created_at.isoformat() if lead.created_at else None
            }
            for lead in leads
        ],
        "total": db.query(Lead).count()
    }


# Queue status
@router.get("/queue-status")
async def get_queue_status():
    """Get Redis queue status"""
    queues = await redis_queue.get_all_queues()
    return {"queues": queues}


# Stats
@router.get("/stats")
async def get_stats(
    db: Session = Depends(get_db)
):
    """Get overall stats"""
    total_leads = db.query(Lead).count()
    success_leads = db.query(Lead).filter(Lead.status == "success").count()
    failed_leads = db.query(Lead).filter(Lead.status == "failed").count()
    pending_leads = db.query(Lead).filter(Lead.status == "pending").count()
    queued_leads = db.query(Lead).filter(Lead.status == "queued").count()
    
    return {
        "total_leads": total_leads,
        "success_leads": success_leads,
        "failed_leads": failed_leads,
        "pending_leads": pending_leads,
        "queued_leads": queued_leads,
        "success_rate": round((success_leads / total_leads * 100) if total_leads > 0 else 0, 2)
    }
