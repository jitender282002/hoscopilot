import re
from typing import Any, Dict, List, Union, Optional

class MaskingService:
    """
    Service to mask PII and PHI data.
    """
    
    # Regex patterns for common PII/PHI
    EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    PHONE_REGEX = r'\b(?:\+?(\d{1,3}))?[-. (]*(\d{3})[-. )]*(\d{3})[-. ]*(\d{4})\b'
    SSN_REGEX = r'\b\d{3}-\d{2}-\d{4}\b'
    IP_REGEX = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
    
    @staticmethod
    def mask_email(email: str) -> str:
        """Masks an email address partially (e.g., j***@example.com)."""
        if not email or '@' not in email:
            return "[EMAIL MASKED]"
        
        parts = email.split('@')
        name = parts[0]
        domain = parts[1]
        
        if len(name) <= 1:
            masked_name = "*"
        else:
            masked_name = name[0] + "*" * (len(name) - 1)
            
        return f"{masked_name}@{domain}"

    @staticmethod
    def mask_phone(phone: str) -> str:
        """Masks a phone number partially (e.g., +1******1234)."""
        if not phone:
            return "[PHONE MASKED]"
        
        # Keep last 4 digits
        digits = re.sub(r'\D', '', phone)
        if len(digits) < 4:
            return "[PHONE MASKED]"
        
        return "*" * (len(phone) - 4) + phone[-4:]

    @staticmethod
    def mask_ssn(text: str) -> str:
        return "[SSN MASKED]"

    @staticmethod
    def mask_ip(ip: str) -> str:
        """Masks an IP address (e.g., 192.168.***.***)."""
        if not ip:
            return "[IP MASKED]"
        parts = ip.split('.')
        if len(parts) != 4:
            return "[IP MASKED]"
        return f"{parts[0]}.{parts[1]}.***.***"

    @staticmethod
    def mask_generic(value: Any) -> str:
        """Generic masker for sensitive strings."""
        return "[MASKED]"

    @staticmethod
    def mask_value(value: Any, mask_type: Optional[str] = None) -> Any:
        """
        Masks a single value based on its type or a specific mask_type.
        """
        if value is None:
            return None
            
        if mask_type == "email":
            return MaskingService.mask_email(str(value))
        elif mask_type == "phone":
            return MaskingService.mask_phone(str(value))
        elif mask_type == "ip":
            return MaskingService.mask_ip(str(value))
        elif mask_type == "ssn":
            return MaskingService.mask_ssn(str(value))
        elif mask_type == "json":
            return MaskingService.mask_data(value)
        elif mask_type == "full":
            return MaskingService.mask_generic(value)
            
        # Fallback to heuristic masking if no type provided
        if isinstance(value, str):
            if re.match(MaskingService.EMAIL_REGEX, value):
                return MaskingService.mask_email(value)
            if re.match(MaskingService.PHONE_REGEX, value):
                return MaskingService.mask_phone(value)
            if re.match(MaskingService.SSN_REGEX, value):
                return MaskingService.mask_ssn(value)
        
        return value

    @staticmethod
    def mask_data(data: Any, sensitive_keys: Optional[List[str]] = None) -> Any:
        """
        Recursively masks PII in a dictionary or list.
        """
        # Always ensure these keys are treated as sensitive
        mandatory_sensitive_keys = ["password", "token", "secret", "key", "signature", "credential"]
        
        if sensitive_keys is None:
            sensitive_keys = ["payload", "config", "email", "phone", "ssn", "credit_card"]
        
        # Combine mandatory and provided keys
        all_sensitive_keys = list(set(mandatory_sensitive_keys + sensitive_keys))

        if isinstance(data, list):
            return [MaskingService.mask_data(item, all_sensitive_keys) for item in data]
        elif isinstance(data, dict):
            masked_dict = {}
            for k, v in data.items():
                key_lower = k.lower()
                
                # STRICT password and username masking
                if "password" in key_lower or "username" in key_lower:
                    masked_dict[k] = "[MASKED]"
                    continue
                
                # Name masking
                if k == "name" or k == "full_name":
                    masked_dict[k] = "[MASKED]"
                    continue

                # ID masking
                if k == "id":
                    masked_dict[k] = "[ID]" # Using generic [ID] as we don't know if it's user or org
                    continue
                if k == "organization_id":
                    masked_dict[k] = "[ORG_ID]"
                    continue
                if k == "user_id":
                    masked_dict[k] = "[USER_ID]"
                    continue

                # Timestamp masking
                if k in ["created_at", "updated_at", "last_login_at", "deleted_at", "restored_at"]:
                    masked_dict[k] = "[MASKED]"
                    continue
                
                # Specific handling for email
                if "email" in key_lower:
                    masked_dict[k] = MaskingService.mask_email(str(v)) if v else None
                    continue
                
                # Specific handling for phone
                if "phone" in key_lower:
                    masked_dict[k] = MaskingService.mask_phone(str(v)) if v else None
                    continue
                
                # Handle URLs with sensitive query params (like AWS signatures)
                if "url" in key_lower and isinstance(v, str) and ("Signature" in v or "AWSAccessKeyId" in v):
                    # Strip query parameters
                    if "?" in v:
                        masked_dict[k] = v.split("?")[0] + "?[PARAMS MASKED]"
                    else:
                        masked_dict[k] = "[URL MASKED]"
                    continue

                # Generic sensitive keys
                if any(sk in key_lower for sk in all_sensitive_keys):
                    masked_dict[k] = MaskingService.mask_generic(v)
                else:
                    masked_dict[k] = MaskingService.mask_data(v, all_sensitive_keys)
            return masked_dict
        return data

    @staticmethod
    def scrub_data(data: Any, sensitive_keys: Optional[List[str]] = None) -> Any:
        """
        Recursively REMOVES sensitive keys/fields from a dictionary or list.
        Used to completely exclude confidential data from responses.
        """
        # Keys to strictly remove
        mandatory_sensitive_keys = [
            "password", "secret", "token", "credential", "signature", 
            "key", "access_token", "refresh_token", "api_key", "api_secret", 
            "auth", "authorization", "cvv", "ssn", "social_security"
        ]
        
        if sensitive_keys is None:
            sensitive_keys = []
            
        all_sensitive_keys = list(set(mandatory_sensitive_keys + sensitive_keys))

        if isinstance(data, list):
            return [MaskingService.scrub_data(item, all_sensitive_keys) for item in data]
        
        elif isinstance(data, dict):
            clean_dict = {}
            for k, v in data.items():
                key_lower = k.lower()
                
                # Check if key contains any sensitive term
                is_sensitive = any(sk in key_lower for sk in all_sensitive_keys)
                
                # Strict check for specific complete matches to avoid over-scrubbing
                # e.g., "key_id" might be fine, but "api_key" is not.
                # For now, we use the broad check as defined in the plan but let's be careful.
                # We will trust the list.
                
                if is_sensitive:
                    continue # Skip this key entirely
                
                # Recursively scrub nested structures
                if isinstance(v, (dict, list)):
                    clean_dict[k] = MaskingService.scrub_data(v, all_sensitive_keys)
                else:
                    clean_dict[k] = v
            
            return clean_dict
            
        return data

    @staticmethod
    def mask_structural_details(text: str) -> str:
        """
        Removes internal database schema details from conversational text.
        This includes table names (like 'aprima_...') and column names.
        """
        if not text or not isinstance(text, str):
            return text
            
        # Pattern to match aprima_ tables
        text = re.sub(r'aprima_[a-z0-9_]+', '[DATA_SOURCE]', text, flags=re.IGNORECASE)
        
        # Pattern to match technical column names in snippets (e.g. 'charge_id', 'patient_uid')
        # This is heuristic and targets common patterns
        text = re.sub(r'\b[a-z_]+_id\b', '[ID]', text, flags=re.IGNORECASE)
        text = re.sub(r'\b[a-z_]+_uid\b', '[UID]', text, flags=re.IGNORECASE)
        
        return text