"""
Database initialization script
Creates default FB App and Funnel for testing
"""
import asyncio
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import FBApp, Funnel
from loguru import logger
import hashlib
import os


def generate_webhook_hash():
    """Generate unique webhook hash"""
    return hashlib.md5(os.urandom(32)).hexdigest()[:16]


def init_db():
    """Initialize database with tables and default data"""
    try:
        logger.info("🔨 Creating database tables...")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        logger.success("✅ Tables created successfully")
        
        # Create default data
        db = SessionLocal()
        
        try:
            # Check if default app exists
            existing_app = db.query(FBApp).filter(FBApp.app_id == "1425191295731237").first()
            
            if not existing_app:
                logger.info("📝 Creating default FB App...")
                
                # Create default FB App (from .env)
                default_app = FBApp(
                    name="Default App",
                    app_id="1425191295731237",
                    app_secret="98381527e24bb7cfb5bf90ea08b09bb7",
                    access_token=os.getenv("FB_ACCESS_TOKEN", ""),
                    verify_token="my_secret_verify_token_2026",
                    webhook_hash=generate_webhook_hash(),
                    is_active=True
                )
                
                db.add(default_app)
                db.commit()
                db.refresh(default_app)
                
                logger.success(f"✅ Default FB App created (ID: {default_app.id})")
                
                # Create default Funnel
                logger.info("📝 Creating default Funnel...")
                
                default_funnel = Funnel(
                    fb_app_id=default_app.id,
                    form_id="default_form",  # Replace with real form ID
                    offer_name="Default Offer",
                    funnel_url="https://default-funnel.com",
                    referer_mask="Default Traffic Source",
                    is_active=True,
                    auto_pause_enabled=True,
                    reject_threshold=5,
                    reject_rate_threshold=0.2
                )
                
                db.add(default_funnel)
                db.commit()
                
                logger.success(f"✅ Default Funnel created (ID: {default_funnel.id})")
            else:
                logger.info("ℹ️ Default FB App already exists")
            
            db.close()
            
        except Exception as e:
            logger.error(f"❌ Error creating default data: {e}")
            db.close()
            raise
        
        logger.success("✅ Database initialized successfully!")
        
    except Exception as e:
        logger.exception(f"💥 Database initialization failed: {e}")
        raise


if __name__ == "__main__":
    init_db()
