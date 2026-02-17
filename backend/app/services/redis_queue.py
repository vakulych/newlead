"""
Redis Queue Service for Lead Management
"""
import redis.asyncio as redis
import json
from typing import Optional, Dict, List
from loguru import logger
from app.config import settings


# Create Redis client
redis_client = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True
)


class RedisQueue:
    """Redis queue manager for leads"""
    
    @staticmethod
    def _get_lead_key(buyer_id: int, os: str, geo: str) -> str:
        """Generate Redis key for lead queue"""
        return f"{settings.REDIS_LEAD_PREFIX}:{buyer_id}:{os}:{geo}"
    
    @staticmethod
    def _get_lock_key(lead_id: str) -> str:
        """Generate Redis key for lead lock"""
        return f"{settings.REDIS_LOCK_PREFIX}:{lead_id}"
    
    @staticmethod
    async def push_lead(
        buyer_id: int,
        os: str,
        geo: str,
        lead_data: Dict
    ) -> bool:
        """
        Push lead to Redis queue
        
        Args:
            buyer_id: Buyer/FB App ID
            os: Operating System (iOS/Android)
            geo: Country code
            lead_data: Lead information
        
        Returns:
            bool: Success status
        """
        try:
            key = RedisQueue._get_lead_key(buyer_id, os, geo)
            lead_json = json.dumps(lead_data)
            
            # Push to list (FIFO queue)
            await redis_client.lpush(key, lead_json)
            
            # Set TTL on the key
            await redis_client.expire(key, settings.LEAD_TTL_SECONDS)
            
            logger.info(
                f"📥 Lead pushed to Redis: "
                f"buyer={buyer_id}, os={os}, geo={geo}, "
                f"lead_id={lead_data.get('lead_id')}"
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to push lead to Redis: {e}")
            return False
    
    @staticmethod
    async def pop_lead(
        buyer_id: int,
        os: str,
        geo: str
    ) -> Optional[Dict]:
        """
        Pop lead from Redis queue (with lock)
        
        Args:
            buyer_id: Buyer/FB App ID
            os: Operating System
            geo: Country code
        
        Returns:
            Optional[Dict]: Lead data or None
        """
        try:
            key = RedisQueue._get_lead_key(buyer_id, os, geo)
            
            # Atomic pop from right (oldest first)
            lead_json = await redis_client.rpop(key)
            
            if not lead_json:
                return None
            
            lead_data = json.loads(lead_json)
            lead_id = lead_data.get("lead_id")
            
            # Create lock
            lock_key = RedisQueue._get_lock_key(lead_id)
            await redis_client.setex(
                lock_key,
                settings.LEAD_LOCK_TTL_SECONDS,
                "locked"
            )
            
            logger.info(
                f"📤 Lead popped from Redis: "
                f"buyer={buyer_id}, os={os}, geo={geo}, "
                f"lead_id={lead_id}"
            )
            
            return lead_data
            
        except Exception as e:
            logger.error(f"Failed to pop lead from Redis: {e}")
            return None
    
    @staticmethod
    async def return_lead(
        buyer_id: int,
        os: str,
        geo: str,
        lead_data: Dict
    ) -> bool:
        """
        Return lead back to queue (e.g., donor mismatch)
        
        Args:
            buyer_id: Buyer/FB App ID
            os: Operating System
            geo: Country code
            lead_data: Lead information
        
        Returns:
            bool: Success status
        """
        try:
            key = RedisQueue._get_lead_key(buyer_id, os, geo)
            lead_json = json.dumps(lead_data)
            
            # Push back to front of queue
            await redis_client.rpush(key, lead_json)
            
            lead_id = lead_data.get("lead_id")
            
            # Release lock
            lock_key = RedisQueue._get_lock_key(lead_id)
            await redis_client.delete(lock_key)
            
            logger.info(f"🔄 Lead returned to queue: lead_id={lead_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to return lead to Redis: {e}")
            return False
    
    @staticmethod
    async def is_locked(lead_id: str) -> bool:
        """
        Check if lead is locked
        
        Args:
            lead_id: Lead ID
        
        Returns:
            bool: True if locked
        """
        try:
            lock_key = RedisQueue._get_lock_key(lead_id)
            exists = await redis_client.exists(lock_key)
            return exists > 0
        except Exception as e:
            logger.error(f"Failed to check lead lock: {e}")
            return False
    
    @staticmethod
    async def release_lock(lead_id: str) -> bool:
        """
        Release lead lock
        
        Args:
            lead_id: Lead ID
        
        Returns:
            bool: Success status
        """
        try:
            lock_key = RedisQueue._get_lock_key(lead_id)
            await redis_client.delete(lock_key)
            logger.info(f"🔓 Lock released: lead_id={lead_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to release lock: {e}")
            return False
    
    @staticmethod
    async def get_queue_size(buyer_id: int, os: str, geo: str) -> int:
        """
        Get size of queue
        
        Args:
            buyer_id: Buyer/FB App ID
            os: Operating System
            geo: Country code
        
        Returns:
            int: Queue size
        """
        try:
            key = RedisQueue._get_lead_key(buyer_id, os, geo)
            size = await redis_client.llen(key)
            return size
        except Exception as e:
            logger.error(f"Failed to get queue size: {e}")
            return 0
    
    @staticmethod
    async def get_all_queues() -> List[Dict]:
        """
        Get info about all queues
        
        Returns:
            List[Dict]: Queue information
        """
        try:
            pattern = f"{settings.REDIS_LEAD_PREFIX}:*"
            keys = []
            
            async for key in redis_client.scan_iter(match=pattern):
                keys.append(key)
            
            queues = []
            for key in keys:
                size = await redis_client.llen(key)
                ttl = await redis_client.ttl(key)
                
                # Parse key: lead:buyer_id:os:geo
                parts = key.split(":")
                if len(parts) >= 4:
                    queues.append({
                        "buyer_id": parts[1],
                        "os": parts[2],
                        "geo": parts[3],
                        "size": size,
                        "ttl": ttl
                    })
            
            return queues
            
        except Exception as e:
            logger.error(f"Failed to get all queues: {e}")
            return []


# Export singleton
redis_queue = RedisQueue()
