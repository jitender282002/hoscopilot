import asyncio
import os
import sys

# Add project root to path
sys.path.append(os.getcwd())

from sqlalchemy import select
from app.infrastructure.db.factory import DBSessionFactory
from app.core.config import get_settings
from app.infrastructure.db.models.admin_user import AdminUserModel
from app.core.security import Argon2PasswordService

async def check_admin():
    settings = get_settings()
    factory = DBSessionFactory(settings)
    # The factory is a callable that returns an async generator
    async for session in factory():
        result = await session.execute(select(AdminUserModel).where(AdminUserModel.username == "superadminacuron"))
        user = result.scalars().first()
        
        if user:
            print(f"User found: ID={user.id}, Username={user.username}, Email={user.email}, IsActive={user.is_active}")
            print(f"Stored Hash: {user.password}")
            # Handle HashedPassword object or string
            password_hash = user.password.value if hasattr(user.password, 'value') else str(user.password)
            
            svc = Argon2PasswordService()
            is_valid = svc.verify("TestPassword@123", password_hash)
            print(f"Password 'TestPassword@123' valid? {is_valid}")
        else:
            print("User 'superadminacuron' NOT FOUND in database.")
        
        # Break after first session usage since we only need one
        break

if __name__ == "__main__":
    asyncio.run(check_admin())
