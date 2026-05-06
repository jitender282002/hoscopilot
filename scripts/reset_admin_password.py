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
from app.domain.shared.value_objects.hashed_password import HashedPassword

async def reset_password():
    settings = get_settings()
    factory = DBSessionFactory(settings)
    
    svc = Argon2PasswordService()
    new_hash = svc.hash("TestPassword@123")
    print(f"New Hash generated: {new_hash}")
    print(f"Type of new_hash: {type(new_hash)}")

    async for session in factory():
        result = await session.execute(select(AdminUserModel).where(AdminUserModel.username == "superadminacuron"))
        user = result.scalars().first()
        
        if user:
            print(f"Updating password for user: {user.username}")
            # Ensure we respect the HashedPassword VO if strict, but SQLAlchemy might map it to string column
            # Checking model definition in previous steps, it seemed mapped.
            # But let's look at how it's used.
            # user.password = HashedPassword(new_hash) OR user.password = new_hash
            # If Composite type, it might be tricky. But usually in these models it's TypeDecorator or just value.
            # The script check_admin_user.py showed user.password as a string (or coercible to string).
            # The check script used: password_hash = user.password.value if hasattr(user.password, 'value') else str(user.password)
            # The output showed: Stored Hash: $argon2id$...
            
            # If it is a string based column we can assign string.
            # If it is a generic type, we might need VO.
            # Let's try assigning HashedPassword VO if possible, or string.
            # Assuming instrumented attribute handles it.
            
            # Based on previous tests: password=HashedPassword("...")
            # new_hash is a HashedPassword object, but model expects string
            user.password = new_hash.value 
            
            session.add(user)
            await session.commit()
            print("Password updated successfully.")
        else:
            print("User 'superadminacuron' NOT FOUND.")
        
        break

if __name__ == "__main__":
    asyncio.run(reset_password())
