"""
Admin Router v9.5 - Full working endpoints for Buyer Panel
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import json, time, random, string
from datetime import datetime, timedelta
from loguru import logger

from app.database import get_db
from app.models import FBApp, Funnel, Lead
from app.services.redis_queue import redis_queue

router = APIRouter()

class SourceSettings(BaseModel):
    platform: str = "meta"
    app_id: str
    app_secret: str
    access_token: str
    form_id: str
    sms_filter: bool = True

class BrokerTest(BaseModel):
    url: str
    api_key: str

class StreamSettings(BaseModel):
    stream_id: str
    name: str
    form_id: Optional[str] = ""
    referer: Optional[str] = ""
    postback: Optional[str] = ""
    test_mode: bool = False
    direct_send: bool = False
    proxy: Optional[str] = ""

class ManualSeedRequest(BaseModel):
    stream_id: Optional[str] = "default"
    firstname: str = "Test"
    lastname: str = "User"
    email: str = "test@example.com"
    phone: str = "+380671234567"
    geo: str = "UA"
    os: str = "iOS"

class ProxyCheck(BaseModel):
    proxy: str

# SOURCE
@router.post("/source")
async def save_source(settings: SourceSettings, db: Session = Depends(get_db)):
    try:
        app = db.query(FBApp).filter(FBApp.app_id == settings.app_id).first()
        if not app:
            import hashlib, secrets
            wh = hashlib.sha256(f"{settings.app_id}{secrets.token_hex(8)}".encode()).hexdigest()[:16]
            app = FBApp(name="Main App", app_id=settings.app_id, app_secret=settings.app_secret,
                       access_token=settings.access_token, verify_token="my_secret_verify_token_2026",
                       webhook_hash=wh, is_active=True)
            db.add(app)
        else:
            app.app_secret = settings.app_secret
            app.access_token = settings.access_token
            app.is_active = True
        db.commit()
        await redis_queue.redis.set("config:sms_filter", "1" if settings.sms_filter else "0")
        await redis_queue.redis.set("config:form_id", settings.form_id)
        return {"success": True}
    except Exception as e:
        logger.exception(e); raise HTTPException(status_code=500, detail=str(e))

@router.get("/source")
async def get_source(db: Session = Depends(get_db)):
    app = db.query(FBApp).first()
    sms = await redis_queue.redis.get("config:sms_filter")
    form_id = await redis_queue.redis.get("config:form_id")
    return {
        "platform": "meta",
        "app_id": app.app_id if app else "",
        "form_id": form_id.decode() if form_id else "",
        "sms_filter": sms != b"0" if sms else True,
        "status": "active" if (app and app.is_active) else "inactive"
    }

# BROKER
@router.post("/test-broker")
async def test_broker(data: BrokerTest):
    try:
        import httpx
        base = data.url.rsplit("/api", 1)[0].rsplit("/get-form", 1)[0]
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get(base)
            return {"success": True, "status_code": r.status_code}
    except Exception as e:
        return {"success": False, "error": str(e)}

@router.post("/broker")
async def save_broker(request: Request):
    body = await request.json()
    await redis_queue.redis.set("config:broker_url", body.get("url", ""))
    return {"success": True}

# STREAM
@router.post("/stream")
async def save_stream(s: StreamSettings, db: Session = Depends(get_db)):
    try:
        await redis_queue.redis.set(f"stream:{s.stream_id}", json.dumps(s.dict()))
        funnel = db.query(Funnel).first()
        if funnel:
            funnel.referer_mask = s.referer or funnel.referer_mask
            funnel.offer_name = s.name or funnel.offer_name
            db.commit()
        return {"success": True, "stream_id": s.stream_id}
    except Exception as e:
        logger.exception(e); raise HTTPException(status_code=500, detail=str(e))

@router.get("/stream/{stream_id}")
async def get_stream(stream_id: str):
    raw = await redis_queue.redis.get(f"stream:{stream_id}")
    if not raw:
        return {"stream_id": stream_id, "name": "Default", "referer": "", "test_mode": False, "direct_send": False}
    return json.loads(raw)

# MANUAL SEED
@router.post("/manual-seed")
async def manual_seed(req: ManualSeedRequest):
    try:
        seed_id = "SEED_" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        lead_data = {
            "lead_id": seed_id, "firstname": req.firstname, "lastname": req.lastname,
            "email": req.email, "phone": req.phone, "geo": req.geo, "os": req.os,
            "lang": "UK", "manual_seed": True, "stream_id": req.stream_id, "created_at": time.time()
        }
        seed_key = f"manual_seed:{req.stream_id}"
        await redis_queue.redis.rpush(seed_key, json.dumps(lead_data))
        await redis_queue.redis.expire(seed_key, 1800)
        logger.success(f"Manual Seed added: {seed_id}")
        test_url = "http://81.90.30.84/white-page/?test_mode=1"
        return {
            "success": True, "seed_id": seed_id, "test_url": test_url,
            "message": f"Тестовый лид добавлен!\n\nЧтобы проверить прямо сейчас, откройте в антидетект браузере с proxy:\n\n{test_url}\n\nСистема сразу выберет ваш тестовый лид и проведет инъекцию без автологина.",
            "lead_data": {"id": seed_id, "name": f"{req.firstname} {req.lastname}", "email": req.email, "phone": req.phone, "geo": req.geo}
        }
    except Exception as e:
        logger.exception(e); raise HTTPException(status_code=500, detail=str(e))

# STATS
@router.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    try:
        total = db.query(Lead).count()
        pending = db.query(Lead).filter(Lead.status.in_(["pending", "queued"])).count()
        success = db.query(Lead).filter(Lead.status == "success").count()
        failed = db.query(Lead).filter(Lead.status == "failed").count()
        mirror = db.query(Lead).filter(Lead.status == "success", Lead.injection_mode.in_(["passive", "ghost"])).count()
        direct = db.query(Lead).filter(Lead.status == "success", Lead.injection_mode == "direct").count()
        threshold = datetime.utcnow() - timedelta(minutes=15)
        stuck = db.query(Lead).filter(Lead.status.in_(["pending", "queued"]), Lead.created_at < threshold).count()

        cooldown_raw = await redis_queue.redis.get("injection_cooldown")
        cooldown_remaining = 0
        if cooldown_raw:
            remaining = 120 - (time.time() - float(cooldown_raw))
            cooldown_remaining = max(0, int(remaining))

        stream_stats = {}
        stream_keys = await redis_queue.redis.keys("stream:*")
        for sk in stream_keys:
            raw = await redis_queue.redis.get(sk)
            if raw:
                try:
                    sd = json.loads(raw)
                    sid = sd.get("stream_id", "?")
                    sname = sd.get("name", sid)
                    qlen = await redis_queue.redis.llen(f"lead:{sid}")
                    seed_len = await redis_queue.redis.llen(f"manual_seed:{sid}")
                    if qlen + seed_len > 0:
                        stream_stats[sname] = {"queue": qlen, "seeds": seed_len}
                except: pass

        seed_keys = await redis_queue.redis.keys("manual_seed:*")
        seed_count = sum([await redis_queue.redis.llen(sk) for sk in seed_keys])

        return {
            "total_leads": total, "pending_leads": pending, "success_leads": success,
            "failed_leads": failed, "mirror_success": mirror, "direct_sent": direct,
            "stuck_leads": stuck, "manual_seeds": seed_count,
            "cooldown_remaining": cooldown_remaining, "stream_stats": stream_stats
        }
    except Exception as e:
        logger.exception(e)
        return {"total_leads": 0, "pending_leads": 0, "success_leads": 0, "failed_leads": 0,
                "mirror_success": 0, "direct_sent": 0, "stuck_leads": 0, "manual_seeds": 0,
                "cooldown_remaining": 0, "stream_stats": {}}

@router.get("/smoothing-status")
async def smoothing_status():
    raw = await redis_queue.redis.get("injection_cooldown")
    if not raw:
        return {"remaining": 0, "active": False}
    remaining = max(0, int(120 - (time.time() - float(raw))))
    return {"remaining": remaining, "active": remaining > 0}

@router.post("/clear-redis")
async def clear_redis():
    try:
        keys = []
        for pattern in ["lead:*", "manual_seed:*", "injection_cooldown"]:
            keys += await redis_queue.redis.keys(pattern)
        if keys:
            await redis_queue.redis.delete(*keys)
        return {"success": True, "cleared": len(keys)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/check-proxy")
async def check_proxy(data: ProxyCheck):
    try:
        parts = data.proxy.strip().split(":")
        if len(parts) < 2:
            return {"success": False, "error": "Формат: host:port или host:port:user:pass"}
        host, port = parts[0], parts[1]
        proxy_url = f"http://{parts[2]}:{parts[3]}@{host}:{port}" if len(parts) == 4 else f"http://{host}:{port}"
        import httpx
        async with httpx.AsyncClient(proxies={"http://": proxy_url, "https://": proxy_url}, timeout=10) as client:
            r = await client.get("https://api.ipify.org?format=json")
            ip = r.json().get("ip", "?")
            if ip == "81.90.30.84":
                return {"success": False, "error": "⛔ Прокси = IP сервера! Использование заблокировано.", "ip": ip}
            return {"success": True, "ip": ip, "country": ""}
    except Exception as e:
        return {"success": False, "error": str(e)}

@router.get("/leads")
async def list_leads(limit: int = 50, offset: int = 0, status: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Lead)
    if status:
        query = query.filter(Lead.status == status)
    leads = query.order_by(Lead.created_at.desc()).offset(offset).limit(limit).all()
    return {
        "leads": [{
            "id": l.id, "fb_lead_id": l.fb_lead_id, "firstname": l.firstname,
            "lastname": l.lastname, "email": l.email, "phone": l.phone,
            "geo": l.geo, "os": l.os, "status": l.status, "injection_mode": l.injection_mode,
            "donor_ip": l.donor_ip, "crm_lead_id": l.crm_lead_id,
            "crm_autologin_link": l.crm_autologin_link,
            "created_at": l.created_at.isoformat() if l.created_at else None
        } for l in leads],
        "total": db.query(Lead).count()
    }

@router.get("/queue-status")
async def queue_status():
    queues = await redis_queue.get_all_queues()
    return {"queues": queues}

# Legacy fb-apps/funnels for backward compat
@router.get("/fb-apps")
async def list_fb_apps(db: Session = Depends(get_db)):
    apps = db.query(FBApp).all()
    return [{"id": a.id, "name": a.name, "app_id": a.app_id, "is_active": a.is_active,
             "webhook_url": f"http://81.90.30.84/webhook/facebook",
             "total_leads": a.total_leads, "total_success": a.total_success, "total_failed": a.total_failed} for a in apps]

@router.get("/funnels")
async def list_funnels(db: Session = Depends(get_db)):
    funnels = db.query(Funnel).all()
    return [{"id": f.id, "form_id": f.form_id, "offer_name": f.offer_name, "is_active": f.is_active,
             "is_paused": f.is_paused, "total_leads": f.total_leads, "total_success": f.total_success,
             "total_failed": f.total_failed, "consecutive_rejects": f.consecutive_rejects} for f in funnels]
