"""
GEO utilities - phone number to country detection
"""
import phonenumbers
from phonenumbers import geocoder
from loguru import logger
from typing import Optional


def parse_phone_country(phone: str) -> Optional[str]:
    """
    Parse country code from phone number
    
    Args:
        phone: Phone number (any format)
    
    Returns:
        Optional[str]: ISO 3166-1 alpha-2 country code (e.g., 'US', 'CH', 'UA')
    """
    try:
        # Try to parse phone number
        parsed = phonenumbers.parse(phone, None)
        
        # Get country code
        country_code = phonenumbers.region_code_for_number(parsed)
        
        if country_code:
            logger.debug(f"📞 Parsed phone {phone} → country {country_code}")
            return country_code
        else:
            logger.warning(f"📞 Could not determine country for phone: {phone}")
            return None
            
    except phonenumbers.NumberParseException as e:
        logger.error(f"📞 Failed to parse phone number {phone}: {e}")
        return None
    except Exception as e:
        logger.error(f"📞 Unexpected error parsing phone: {e}")
        return None


def get_phone_region_name(phone: str) -> Optional[str]:
    """
    Get region name from phone number
    
    Args:
        phone: Phone number
    
    Returns:
        Optional[str]: Region name (e.g., 'United States', 'Switzerland')
    """
    try:
        parsed = phonenumbers.parse(phone, None)
        region = geocoder.description_for_number(parsed, "en")
        return region if region else None
    except Exception as e:
        logger.error(f"Failed to get region name: {e}")
        return None


def is_valid_phone(phone: str) -> bool:
    """
    Check if phone number is valid
    
    Args:
        phone: Phone number
    
    Returns:
        bool: True if valid
    """
    try:
        parsed = phonenumbers.parse(phone, None)
        return phonenumbers.is_valid_number(parsed)
    except:
        return False


def format_phone_international(phone: str) -> Optional[str]:
    """
    Format phone in international format
    
    Args:
        phone: Phone number
    
    Returns:
        Optional[str]: Formatted phone (e.g., '+41 44 668 18 00')
    """
    try:
        parsed = phonenumbers.parse(phone, None)
        formatted = phonenumbers.format_number(
            parsed,
            phonenumbers.PhoneNumberFormat.INTERNATIONAL
        )
        return formatted
    except Exception as e:
        logger.error(f"Failed to format phone: {e}")
        return None


# Country name mapping (for funnel language detection)
COUNTRY_LANGUAGES = {
    "US": "EN",
    "GB": "EN",
    "CA": "EN",
    "AU": "EN",
    "CH": "DE",  # Switzerland - German by default
    "DE": "DE",
    "AT": "DE",
    "FR": "FR",
    "BE": "FR",
    "ES": "ES",
    "IT": "IT",
    "PL": "PL",
    "UA": "UK",  # Ukraine
    "RU": "RU",
    "CZ": "CS",
    "SK": "SK",
    "RO": "RO",
    "BG": "BG",
    "GR": "EL",
    "TR": "TR",
    "SE": "SV",
    "NO": "NO",
    "DK": "DA",
    "FI": "FI",
    "NL": "NL",
    "PT": "PT",
    "BR": "PT",
    "MX": "ES",
    "AR": "ES",
    "CL": "ES",
    "CO": "ES",
}


def get_country_language(country_code: str) -> str:
    """
    Get default language for country
    
    Args:
        country_code: ISO country code
    
    Returns:
        str: Language code (defaults to EN)
    """
    return COUNTRY_LANGUAGES.get(country_code.upper(), "EN")
