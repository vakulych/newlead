"""
Celery background tasks
"""
from app.celery_app import celery_app
from app.database import SessionLocal
from app.models import Lead, SystemLog
from loguru import logger
from datetime import datetime, timedelta


@celery_app.task(name="app.tasks.check_expired_leads")
def check_expired_leads():
    """
    Check for leads that have been in 'locked' status too long
    This can happen if JS crashed or donor closed tab before submission
    """
    try:
        db = SessionLocal()
        
        # Find leads locked for more than 5 minutes
        threshold = datetime.utcnow() - timedelta(minutes=5)
        
        expired_leads = db.query(Lead).filter(
            Lead.status == "locked",
            Lead.updated_at < threshold
        ).all()
        
        if expired_leads:
            logger.info(f"Found {len(expired_leads)} expired locked leads")
            
            for lead in expired_leads:
                # Mark as failed
                lead.status = "failed"
                logger.warning(
                    f"Expired lead marked as failed: "
                    f"id={lead.id}, locked_since={lead.updated_at}"
                )
            
            db.commit()
        
        db.close()
        
        return {"checked": True, "expired": len(expired_leads)}
        
    except Exception as e:
        logger.error(f"Error checking expired leads: {e}")
        return {"checked": False, "error": str(e)}


@celery_app.task(name="app.tasks.cleanup_old_logs")
def cleanup_old_logs():
    """
    Cleanup old system logs (older than 30 days)
    """
    try:
        db = SessionLocal()
        
        threshold = datetime.utcnow() - timedelta(days=30)
        
        deleted = db.query(SystemLog).filter(
            SystemLog.timestamp < threshold
        ).delete()
        
        db.commit()
        db.close()
        
        logger.info(f"Cleaned up {deleted} old system logs")
        
        return {"cleaned": True, "deleted": deleted}
        
    except Exception as e:
        logger.error(f"Error cleaning up logs: {e}")
        return {"cleaned": False, "error": str(e)}
