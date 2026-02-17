"""
Main FastAPI application
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
from loguru import logger
import sys

from app.config import settings
from app.database import engine, Base
from app.routers import webhook, injector, admin, loader
from app.services.telegram import send_telegram_message


# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> | <level>{message}</level>",
    level="DEBUG" if settings.DEBUG else "INFO"
)
logger.add(
    "logs/app.log",
    rotation="100 MB",
    retention="30 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} | {message}",
    level="INFO"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    
    # Create database tables
    logger.info("📊 Creating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.success("✅ Database tables created successfully")
    except Exception as e:
        logger.error(f"❌ Failed to create database tables: {e}")
    
    # Test Redis connection
    logger.info("🔴 Testing Redis connection...")
    try:
        from app.services.redis_queue import redis_client
        await redis_client.ping()
        logger.success("✅ Redis connection successful")
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {e}")
    
    # Test Telegram bot
    logger.info("📱 Testing Telegram bot...")
    try:
        await send_telegram_message(
            f"🟢 <b>{settings.APP_NAME} Started</b>\n\n"
            f"Version: {settings.APP_VERSION}\n"
            f"Server: {settings.HOST}:{settings.PORT}\n"
            f"Debug Mode: {settings.DEBUG}"
        )
        logger.success("✅ Telegram bot working")
    except Exception as e:
        logger.warning(f"⚠️ Telegram bot test failed: {e}")
    
    logger.success(f"✅ {settings.APP_NAME} is ready!")
    
    # START DIRECT SEND WORKER
    try:
        import asyncio
        from app.services.direct_send import start_direct_send_worker
        asyncio.create_task(start_direct_send_worker())
        logger.success("✅ Direct Send Worker started")
    except Exception as e:
        logger.warning(f"⚠️ Direct Send Worker failed to start: {e}")
    
    yield
    
    # Shutdown
    logger.info(f"🛑 Shutting down {settings.APP_NAME}...")
    await send_telegram_message(
        f"🔴 <b>{settings.APP_NAME} Stopped</b>\n\n"
        f"Server shutdown completed"
    )


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Lead Injection System with Stealth Technology",
    lifespan=lifespan
)


# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(webhook.router, prefix="/webhook", tags=["Facebook Webhook"])
app.include_router(injector.router, prefix="/api/v1", tags=["Injector API"])
app.include_router(loader.router, prefix="/api/js", tags=["JS Loader"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin Panel"])


# Root endpoint
@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Detailed health check"""
    from app.services.redis_queue import redis_client
    from app.database import SessionLocal
    
    health = {
        "app": "healthy",
        "database": "unknown",
        "redis": "unknown"
    }
    
    # Check database
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        health["database"] = "healthy"
    except Exception as e:
        health["database"] = f"unhealthy: {str(e)}"
        logger.error(f"Database health check failed: {e}")
    
    # Check Redis
    try:
        await redis_client.ping()
        health["redis"] = "healthy"
    except Exception as e:
        health["redis"] = f"unhealthy: {str(e)}"
        logger.error(f"Redis health check failed: {e}")
    
    return health


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions"""
    logger.exception(f"Unhandled exception: {exc}")
    
    # Send to Telegram in production
    if not settings.DEBUG:
        try:
            await send_telegram_message(
                f"🚨 <b>UNHANDLED EXCEPTION</b>\n\n"
                f"Path: {request.url.path}\n"
                f"Method: {request.method}\n"
                f"Error: {str(exc)}"
            )
        except:
            pass
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
