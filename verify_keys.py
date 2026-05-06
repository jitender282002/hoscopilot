
import os
import sys
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

def check_key_pair(private_path, public_path):
    print(f"Checking pair: {private_path} and {public_path}")
    try:
        with open(private_path, "rb") as f:
            private_key = serialization.load_pem_private_key(
                f.read(),
                password=None,
                backend=default_backend()
            )
        
        with open(public_path, "rb") as f:
            public_key = serialization.load_pem_public_key(
                f.read(),
                backend=default_backend()
            )
            
        # Sign something and verify it
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding
        
        message = b"test message"
        signature = private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        public_key.verify(
            signature,
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        # Also check if public key derived from private key matches the loaded public key
        derived_public = private_key.public_key()
        derived_bytes = derived_public.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        loaded_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        if derived_bytes == loaded_bytes:
            print("  -> VALID PAIR")
            return True
        else:
            print("  -> INVALID PAIR: Derived public key does not match loaded public key")
            return False
            
    except Exception as e:
        print(f"  -> ERROR: {e}")
        return False

print("--- Checking Environment Variables ---")
print(f"JWT_PRIVATE_KEY set: {'JWT_PRIVATE_KEY' in os.environ}")
print(f"JWT_PUBLIC_KEY set: {'JWT_PUBLIC_KEY' in os.environ}")
print(f"JWT_PRIVATE_KEY_PATH: {os.environ.get('JWT_PRIVATE_KEY_PATH')}")
print(f"JWT_PUBLIC_KEY_PATH: {os.environ.get('JWT_PUBLIC_KEY_PATH')}")

print("\n--- Checking Key Files ---")
root_dir = Path("/Users/pulkitmehta/Desktop/acuron/acuron-be")
app_dir = root_dir / "app"

keys_dir = root_dir / "keys"
app_keys_dir = app_dir / "keys"

check_key_pair(keys_dir / "jwt_private_key.pem", keys_dir / "jwt_public_key.pem")
check_key_pair(app_keys_dir / "jwt_private_key.pem", app_keys_dir / "jwt_public_key.pem")
