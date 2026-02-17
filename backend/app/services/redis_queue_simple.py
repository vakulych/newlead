"""
Simplified Redis Queue Service (NO DATABASE)
"""
import redis.asyncio as redis
import json
from loguru import logger
from typing import Optional, Dict, Any

from app.config import settings


# Redis client
redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    password=settings.REDIS_PASSWORD,
    decode_responses=True
)


async def add_lead_to_queue(
    buyer_id: int,
    os: str,
    geo: str,
    lead_data: Dict[str, Any]
) -> bool:
    """
    Add lead to Redis queue
    
    Queue key format: lead:{buyer_id}:{os}:{geo}
    TTL: 30 minutes
    """
    try:
        queue_key = f"lead:{buyer_id}:{os}:{geo}"
        
        # Serialize lead data
        lead_json = json.dumps(lead_data)
        
        # Push to queue (LPUSH = add to beginning)
        await redis_client.lpush(queue_key, lead_json)
        
        # Set TTL (30 minutes)
        await redis_client.expire(queue_key, 1800)
        
        logger.info(
            f"📥 Lead added to queue: "
            f"key={queue_key}, lead_id={lead_data.get('lead_id')}"
        )
        
        return True
        
    except Exception as e:
        logger.exception(f"Error adding lead to queue: {e}")
        return False


async def get_lead_from_queue(
    buyer_id: int,
    os: str,
    geo: str
) -> Optional[Dict[str, Any]]:
    """
    Get lead from Redis queue (pop from end)
    
    Returns:
        Lead data dict or None
    """
    try:
        queue_key = f"lead:{buyer_id}:{os}:{geo}"
        
        # Pop from queue (RPOP = take from end, oldest first)
        lead_json = await redis_client.rpop(queue_key)
        
        if not lead_json:
            return None
        
        # Deserialize
        lead_data = json.loads(lead_json)
        
        logger.info(
            f"📤 Lead popped from queue: "
            f"key={queue_key}, lead_id={lead_data.get('lead_id')}"
        )
        
        return lead_data
        
    except Exception as e:
        logger.exception(f"Error getting lead from queue: {e}")
        return None


async def return_lead_to_queue(
    buyer_id: int,
    os: str,
    geo: str,
    lead_data: Dict[str, Any]
) -> bool:
    """
    Return lead back to queue (if donor mismatch)
    """
    try:
        queue_key = f"lead:{buyer_id}:{os}:{geo}"
        
        lead_json = json.dumps(lead_data)
        
        # Push back to beginning (LPUSH)
        await redis_client.lpush(queue_key, lead_json)
        
        logger.info(
            f"🔄 Lead returned to queue: "
            f"key={queue_key}, lead_id={lead_data.get('lead_id')}"
        )
        
        return True
        
    except Exception as e:
        logger.exception(f"Error returning lead to queue: {e}")
        return False


async def mark_lead_as_processed(lead_id: str, status: str, crm_response: dict):
    """
    Mark lead as processed in Redis (for tracking)
    
    Key format: processed:{lead_id}
    TTL: 7 days
    """
    try:
        key = f"processed:{lead_id}"
        
        data = {
            "lead_id": lead_id,
            "status": status,
            "crm_response": crm_response,
            "processed_at": str(json.dumps({"timestamp": "now"}))
        }
        
        # Store as hash
        await redis_client.hset(key, mapping=data)
        
        # Set TTL (7 days)
        await redis_client.expire(key, 604800)
        
        logger.info(f"✅ Lead marked as processed: {lead_id}, status={status}")
        
        return True
        
    except Exception as e:
        logger.exception(f"Error marking lead as processed: {e}")
        return False


async def check_if_processed(lead_id: str) -> Optional[str]:
    """
    Check if lead was already processed
    
    Returns:
        Status or None
    """
    try:
        key = f"processed:{lead_id}"
        
        status = await redis_client.hget(key, "status")
        
        return status
        
    except Exception as e:
        logger.exception(f"Error checking if processed: {e}")
        return None


# Export for backward compatibility
class RedisQueue:
    """Wrapper class for compatibility"""
    
    @staticmethod
    async def pop_lead(buyer_id: int, os: str, geo: str):
        return await get_lead_from_queue(buyer_id, os, geo)
    
    @staticmethod
    async def return_lead(buyer_id: int, os: str, geo: str, lead_data: dict):
        return await return_lead_to_queue(buyer_id, os, geo, lead_data)
    
    @property
    def redis(self):
        return redis_client


redis_queue = RedisQueue()
