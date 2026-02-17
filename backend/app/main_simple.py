"""
Simplified FastAPI Application (NO DATABASE)
Everything stored in Redis only - for quick demo
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from app.config import settings
from app.routers import webhook_simple, injector_simple, loader


# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan> - <level>{message}</level>"
)


# Create FastAPI app
app = FastAPI(
    title="Lead Injector - Quick Demo",
    description="Simplified version for quick deployment",
    version="1.0.0-simple"
)


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup
@app.on_event("startup")
async def startup():
    logger.info("🚀 Starting Lead Injector (SIMPLIFIED)")
    logger.info("📦 Using Redis ONLY (no PostgreSQL)")
    
    # Test Redis
    try:
        from app.services.redis_queue_simple import redis_client
        await redis_client.ping()
        logger.success("✅ Redis connected")
    except Exception as e:
        logger.error(f"❌ Redis error: {e}")
    
    # Test Telegram
    try:
        from app.services.telegram import send_telegram_message
        await send_telegram_message(
            "🟢 <b>Lead Injector Started</b>\n\n"
            "Mode: Simplified (Demo)\n"
            f"Server: {settings.BACKEND_URL}"
        )
        logger.success("✅ Telegram working")
    except Exception as e:
        logger.warning(f"⚠️ Telegram error: {e}")
    
    logger.success("✅ System ready!")


# Health check
@app.get("/")
async def root():
    return {
        "app": "Lead Injector",
        "version": "1.0.0-simple",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check"""
    from app.services.redis_queue_simple import redis_client
    
    try:
        await redis_client.ping()
        return {
            "app": "healthy",
            "redis": "healthy"
        }
    except Exception as e:
        return {
            "app": "unhealthy",
            "redis": f"error: {str(e)}"
        }


# Include routers
app.include_router(
    webhook_simple.router,
    prefix="/webhook",
    tags=["Facebook Webhook"]
)

app.include_router(
    injector_simple.router,
    prefix="/api/v1",
    tags=["Injector API"]
)

app.include_router(
    loader.router,
    prefix="/api/js",
    tags=["JS Loader"]
)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
