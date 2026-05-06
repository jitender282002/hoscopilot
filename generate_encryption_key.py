#!/usr/bin/env python3
"""Generate a secure encryption key for AES-256-GCM."""
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Generate a 256-bit (32-byte) key
key = AESGCM.generate_key(bit_length=256)

# Encode as base64 for easy storage in .env
key_b64 = base64.b64encode(key).decode('utf-8')

print("=" * 60)
print("Generated Encryption Key for AES-256-GCM")
print("=" * 60)
print()
print("Add this to your .env file:")
print()
print(f"ENCRYPTION_KEY={key_b64}")
print()
print("=" * 60)
print("IMPORTANT: Keep this key secret!")
print("Share it securely with your frontend team.")
print("=" * 60)
