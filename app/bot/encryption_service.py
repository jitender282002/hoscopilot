import os
import base64
from typing import Any, Dict, List, Optional
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.backends import default_backend
import secrets
import logging
from app.core.config import get_settings

logger = logging.getLogger(__name__)

class EncryptionService:
    """
    Service to encrypt/decrypt sensitive data for frontend consumption.
    Uses AES-256-GCM for authenticated encryption.
    """
    
    # Fields that should be encrypted
    # ENCRYPTED_FIELDS = {
    #     "password", "email", "name","full_name",
    #     "phone", "phone_number", "ssn", "credit_card",
    #     "token", "secret", "signature", "credential"
    # }
    ENCRYPTED_FIELDS = {
        # Credentials
        "password", "token", "secret", "signature", "credential",
        "access_token", "refresh_token", "api_key", "api_secret",
        
        # Personal Identity
        "email", "name", "full_name", "first_name", "last_name",
        "ssn", "social_security", "tax_id", "driver_license",
        "date_of_birth", "dob", "birth_date", "provider",
        
        # Claims/Billing
        "payer", "plan", "superbill", "site",
        
        # Contact Info
        "phone", "phone_number", "mobile", "cell_phone", "fax",
        "address", "street", "city", "state", "zip", "postal_code",
        "emergency_contact", "contact_name", "contact_phone",
        
        # Financial
        "credit_card", "card_number", "cvv", "expiry",
        "bank_account", "routing_number", "account_number",
        "billing_address",
        
        # Medical (if applicable)
        "patient_id", "mrn", "medical_record_number",
        "diagnosis", "prescription", "medication",
        "insurance_number", "policy_number", "procedure",
        
        # Audit/Tracking
        "ip_address", "user_agent", "device_id",
        "location", "geolocation",
    }
    # Fields that should remain unencrypted for functionality
    UNENCRYPTED_FIELDS = {
        "id", "organization_id", "user_id", "role", "is_active",
        "status", "permissions", "created_by", "deleted_by_admin_id",
        "deleted_by_org_user_id", "restored_by_admin_id", "restored_by_org_user_id"
    }
    
    @staticmethod
    def get_encryption_key() -> bytes:
        """
        Get the encryption key from central settings.
        Raises ValueError if not set.
        """
        settings = get_settings()
        key_secret = settings.ENCRYPTION_KEY
        
        if not key_secret:
            logger.error("No ENCRYPTION_KEY set in configuration.")
            raise ValueError(
                "ENCRYPTION_KEY is not configured. "
                "Please add a valid base64-encoded 32-byte key to your .env file."
            )
        
        key_b64 = key_secret.get_secret_value()
        try:
            return base64.b64decode(key_b64)
        except Exception as e:
            logger.error(f"Failed to decode ENCRYPTION_KEY: {e}")
            raise ValueError(f"Invalid ENCRYPTION_KEY format: {e}")
    
    @staticmethod
    def encrypt(value: str, key: Optional[bytes] = None) -> str:
        """
        Encrypt a string value using AES-256-GCM.
        
        Args:
            value: The plaintext string to encrypt
            key: Optional encryption key (uses env var if not provided)
            
        Returns:
            Base64-encoded string containing IV + ciphertext + tag
        """
        if not value:
            return value
            
        if key is None:
            key = EncryptionService.get_encryption_key()
        
        # Generate a random 96-bit IV (12 bytes is recommended for GCM)
        iv = secrets.token_bytes(12)
        
        # Create AESGCM cipher
        aesgcm = AESGCM(key)
        
        # Encrypt the value
        ciphertext = aesgcm.encrypt(iv, value.encode('utf-8'), None)
        
        # Combine IV + ciphertext and encode as base64
        encrypted_data = iv + ciphertext
        return base64.b64encode(encrypted_data).decode('utf-8')
    
    @staticmethod
    def decrypt(encrypted_value: str, key: Optional[bytes] = None) -> str:
        """
        Decrypt an AES-256-GCM encrypted value.
        
        Args:
            encrypted_value: Base64-encoded string containing IV + ciphertext + tag
            key: Optional encryption key (uses env var if not provided)
            
        Returns:
            Decrypted plaintext string
        """
        if not encrypted_value:
            return encrypted_value
            
        if key is None:
            key = EncryptionService.get_encryption_key()
        
        # Decode from base64
        encrypted_data = base64.b64decode(encrypted_value)
        
        # Extract IV (first 12 bytes) and ciphertext (rest)
        iv = encrypted_data[:12]
        ciphertext = encrypted_data[12:]
        
        # Create AESGCM cipher
        aesgcm = AESGCM(key)
        
        # Decrypt
        plaintext = aesgcm.decrypt(iv, ciphertext, None)
        return plaintext.decode('utf-8')
    
    @staticmethod
    def should_encrypt_field(field_name: str) -> bool:
        """
        Determine if a field should be encrypted based on its name.
        """
        field_lower = field_name.lower()
        
        # Check if explicitly unencrypted
        if field_name in EncryptionService.UNENCRYPTED_FIELDS:
            return False
        
        # Check if matches encrypted field patterns
        for encrypted_field in EncryptionService.ENCRYPTED_FIELDS:
            if encrypted_field in field_lower:
                return True
        
        # Special handling for timestamps (encrypt them)
        if field_name in ["last_login_at", "deleted_at", "restored_at"]:
            return True
        
        return False
    
    @staticmethod
    def encrypt_data(data: Any, key: Optional[bytes] = None) -> Any:
        """
        Recursively encrypt sensitive fields in a dictionary or list.
        
        Args:
            data: Data structure to encrypt (dict, list, or primitive)
            key: Optional encryption key
            
        Returns:
            Data structure with sensitive fields encrypted
        """
        if key is None:
            key = EncryptionService.get_encryption_key()
        
        if isinstance(data, list):
            return [EncryptionService.encrypt_data(item, key) for item in data]
        
        elif isinstance(data, dict):
            encrypted_dict = {}
            for k, v in data.items():
                if v is None:
                    encrypted_dict[k] = None
                elif EncryptionService.should_encrypt_field(k):
                    # Encrypt the value
                    if isinstance(v, str):
                        encrypted_dict[k] = EncryptionService.encrypt(v, key)
                    else:
                        # Convert to string, encrypt, and mark as encrypted
                        encrypted_dict[k] = EncryptionService.encrypt(str(v), key)
                elif isinstance(v, (dict, list)):
                    # Recursively process nested structures
                    encrypted_dict[k] = EncryptionService.encrypt_data(v, key)
                else:
                    # Keep as-is
                    encrypted_dict[k] = v
            
            return encrypted_dict
        
        return data
    
    @staticmethod
    def decrypt_data(data: Any, key: Optional[bytes] = None) -> Any:
        """
        Recursively decrypt encrypted fields in a dictionary or list.
        
        Args:
            data: Data structure to decrypt (dict, list, or primitive)
            key: Optional encryption key
            
        Returns:
            Data structure with encrypted fields decrypted
        """
        if key is None:
            key = EncryptionService.get_encryption_key()
        
        if isinstance(data, list):
            return [EncryptionService.decrypt_data(item, key) for item in data]
        
        elif isinstance(data, dict):
            decrypted_dict = {}
            for k, v in data.items():
                if v is None:
                    decrypted_dict[k] = None
                elif EncryptionService.should_encrypt_field(k) and isinstance(v, str):
                    try:
                        # Try to decrypt
                        decrypted_dict[k] = EncryptionService.decrypt(v, key)
                    except Exception:
                        # If decryption fails, keep original value
                        decrypted_dict[k] = v
                elif isinstance(v, (dict, list)):
                    # Recursively process nested structures
                    decrypted_dict[k] = EncryptionService.decrypt_data(v, key)
                else:
                    # Keep as-is
                    decrypted_dict[k] = v
            
            return decrypted_dict
        
        return data

    @staticmethod
    def encrypt_sensitive_values_in_text(text: str, data: Any, key: Optional[bytes] = None) -> str:
        """
        Identify sensitive values in data and encrypt them if they appear in text.
        
        Args:
            text: The natural language text to process.
            data: The raw data (records) used to generate the text.
            key: Optional encryption key.
            
        Returns:
            Text with sensitive values replaced by encrypted blobs.
        """
        if not text or not data:
            return text
            
        if key is None:
            key = EncryptionService.get_encryption_key()
            
        # 1. Collect all sensitive values from data
        sensitive_values = set()
        
        def collect_sensitive(obj):
            if isinstance(obj, list):
                for item in obj:
                    collect_sensitive(item)
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    if v is not None and EncryptionService.should_encrypt_field(k):
                        if isinstance(v, (str, int, float)):
                            sensitive_values.add(str(v))
                    if isinstance(v, (dict, list)):
                        collect_sensitive(v)
        
        collect_sensitive(data)
        
        # Expand sensitive values with common formatting (especially for phones)
        expanded_values = set(sensitive_values)
        for val in sensitive_values:
            # Check if it looks like a phone number (digits only, length 10-11)
            digits = "".join(filter(str.isdigit, val))
            if len(digits) in [10, 11]:
                # Assume 10 digit standard: Area(3) + Prefix(3) + Line(4)
                d = digits[-10:] # Last 10 digits
                
                # Generate variations
                variations = [
                    f"{d[:3]}-{d[3:6]}-{d[6:]}",       # 123-456-7890
                    f"({d[:3]}) {d[3:6]}-{d[6:]}",     # (123) 456-7890
                    f"{d[:3]}.{d[3:6]}.{d[6:]}",       # 123.456.7890
                    f"{d[:3]} {d[3:6]} {d[6:]}",       # 123 456 7890
                    digits,                            # 1234567890
                ]
                expanded_values.update(variations)
        
        if not expanded_values:
            return text
            
        # 2. Sort values by length (descending) to avoid partial replacements
        sorted_values = sorted(list(expanded_values), key=len, reverse=True)
        
        # 3. Perform replacements
        result_text = text
        for val in sorted_values:
            # Avoid encrypting very short strings or numeric digits that might be common
            if not val or len(val) < 3: 
                continue
            
            if val in result_text:
                encrypted_val = EncryptionService.encrypt(val, key)
                result_text = result_text.replace(val, encrypted_val)
                
        return result_text
