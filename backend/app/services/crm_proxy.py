"""
CRM Proxy Service - Invisible Bridge to Broker
Handles header spoofing and IP forwarding
"""
import httpx
from loguru import logger
from typing import Dict, Any, Optional
from app.config import settings


class CRMProxyService:
    """CRM Broker API Proxy with header spoofing"""
    
    @staticmethod
    async def submit_lead(
        firstname: str,
        lastname: str,
        email: str,
        phone: str,
        geo: str,
        funnel: str,
        lang: str,
        donor_ip: str,
        donor_user_agent: str,
        donor_headers: Dict[str, str],
        click_id: Optional[str] = None,
        s1: Optional[str] = None,
        s2: Optional[str] = None,
        s3: Optional[str] = None,
        s4: Optional[str] = None,
        comment: Optional[str] = None,
        referer_mask: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Submit lead to CRM broker with header spoofing
        
        Args:
            firstname: First name
            lastname: Last name
            email: Email
            phone: Phone number
            geo: Country code (ISO 3166-1 alpha-2)
            funnel: Funnel name/URL
            lang: Language code
            donor_ip: Real donor IP address
            donor_user_agent: Real donor User-Agent
            donor_headers: All donor headers (sec-ch-ua, etc)
            click_id: Click ID for tracking
            s1-s4: Sub IDs
            comment: Comment
            referer_mask: What to show in Referer header
        
        Returns:
            Dict with CRM response
        """
        try:
            # Prepare request params
            params = {
                "key": settings.CRM_API_KEY,
                "firstname": firstname,
                "lastname": lastname,
                "email": email,
                "phone": phone,
                "geo": geo.upper(),
                "funnel": funnel,
                "lang": lang.upper(),
                "ip2": donor_ip,
            }
            
            # Add optional params
            if click_id:
                params["cid"] = click_id
            if comment:
                params["comment"] = comment
            if s1:
                params["s1"] = s1
            if s2:
                params["s2"] = s2
            if s3:
                params["s3"] = s3
            if s4:
                params["s4"] = s4
            
            # Build spoofed headers
            headers = {
                "User-Agent": donor_user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": donor_headers.get("accept-language", "en-US,en;q=0.9"),
                "Accept-Encoding": "gzip, deflate, br",
                "DNT": "1",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
            }
            
            # Add Client Hints (critical for mobile detection)
            if "sec-ch-ua" in donor_headers:
                headers["Sec-CH-UA"] = donor_headers["sec-ch-ua"]
            if "sec-ch-ua-mobile" in donor_headers:
                headers["Sec-CH-UA-Mobile"] = donor_headers["sec-ch-ua-mobile"]
            if "sec-ch-ua-platform" in donor_headers:
                headers["Sec-CH-UA-Platform"] = donor_headers["sec-ch-ua-platform"]
            
            # Set Referer (masked)
            if referer_mask:
                headers["Referer"] = referer_mask
            # else: no Referer header (appears as Direct traffic)
            
            # Set Origin to null (looks like WebView)
            headers["Origin"] = "null"
            
            # X-Forwarded-For (donor IP)
            headers["X-Forwarded-For"] = donor_ip
            headers["X-Real-IP"] = donor_ip
            
            logger.info(
                f"🔄 Submitting lead to CRM: "
                f"email={email}, phone={phone}, geo={geo}, "
                f"donor_ip={donor_ip}"
            )
            
            logger.debug(f"CRM Request params: {params}")
            logger.debug(f"CRM Request headers: {headers}")
            
            # Make request to CRM
            async with httpx.AsyncClient(follow_redirects=True) as client:
                response = await client.get(
                    settings.CRM_API_URL,
                    params=params,
                    headers=headers,
                    timeout=30
                )
                
                # Log response
                logger.info(
                    f"📥 CRM Response: "
                    f"status={response.status_code}, "
                    f"body={response.text[:500]}"
                )
                
                # Parse JSON response
                if response.status_code == 200:
                    try:
                        data = response.json()
                        
                        # Log parsed response
                        logger.info(
                            f"✅ CRM parsed response: "
                            f"status={data.get('status')}, "
                            f"autologin={data.get('autologin')}, "
                            f"errors={data.get('errors')}, "
                            f"id={data.get('id')}"
                        )
                        
                        return {
                            "success": True,
                            "status_code": response.status_code,
                            "data": data,
                            "raw_response": response.text
                        }
                        
                    except Exception as e:
                        logger.error(f"Failed to parse CRM JSON response: {e}")
                        return {
                            "success": False,
                            "status_code": response.status_code,
                            "error": "Invalid JSON response",
                            "raw_response": response.text
                        }
                else:
                    logger.error(
                        f"❌ CRM request failed: "
                        f"status={response.status_code}"
                    )
                    return {
                        "success": False,
                        "status_code": response.status_code,
                        "error": f"HTTP {response.status_code}",
                        "raw_response": response.text
                    }
                    
        except httpx.TimeoutException:
            logger.error("⏱️ CRM request timeout")
            return {
                "success": False,
                "error": "Request timeout"
            }
        except Exception as e:
            logger.exception(f"💥 CRM request exception: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def parse_crm_response(response_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse CRM response and extract key info
        
        Args:
            response_data: Raw CRM response
        
        Returns:
            Dict with parsed info
        """
        try:
            data = response_data.get("data", {})
            
            status = data.get("status", 0)
            autologin = data.get("autologin", 0)
            autologin_link = data.get("autologin_link", "")
            errors = data.get("errors", 0)
            crm_lead_id = data.get("id", "")
            
            # Determine if successful
            is_success = (status == 1 and errors == 0)
            is_duplicate = (errors == 2)  # Typically error code 2 means duplicate
            
            return {
                "is_success": is_success,
                "is_duplicate": is_duplicate,
                "status": status,
                "autologin": bool(autologin),
                "autologin_link": autologin_link,
                "error_code": errors,
                "crm_lead_id": crm_lead_id
            }
            
        except Exception as e:
            logger.error(f"Error parsing CRM response: {e}")
            return {
                "is_success": False,
                "is_duplicate": False,
                "error": str(e)
            }


# Export singleton
crm_proxy = CRMProxyService()
