import asyncio
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from app.bootstrap.application import ApplicationContainer
from app.core.config import get_settings
from app.domain.enums import AdminRoleEnum
from app.domain.admin_users.entities import AdminUser
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.username import Username
from app.domain.shared.value_objects.hashed_password import HashedPassword
from loguru import logger

async def seed_admin():
    settings = get_settings()
    
    # Initialize container
    container = ApplicationContainer()
    container.config.from_dict(settings.model_dump())
    container.wire(packages=["app.presentation", "app.core"])

    # Get dependencies
    repo = container.admin_users_container.admin_user_repository()
    uow = container.unit_of_work()
    password_service = container.admin_users_container.unified_password_service()
    
    email_str = "superadmin@acuron.ai"
    username_str = "superadmin"
    password_plain = "SuperAdmin1!"
    
    logger.info(f"Checking for existing admin: {email_str}")

    try:
        # Repository operations must be within UoW context
        async with uow:
            # Check if user exists (repo methods depend on active session)
            # get_by_email takes EmailStr (str) not Email object for the argument type based on repository_impl signature
            # repository_impl.py: async def get_by_email(self, email: EmailStr) -> Optional[AdminUser]:
            existing = await repo.get_by_email(email_str)
            
            if existing:
                logger.info(f"ℹ️ Superadmin user {email_str} already exists. Updating password...")
                hashed_pwd_str = await password_service.hash_password(password_plain)
                # Update password directly on the model via repo.save or update
                # AdminUser entity needs to be updated. 
                # Repo update takes AdminUser.
                
                # Check if we can change password methods in entity?
                # Using change_password method
                new_hashed = HashedPassword(hashed_pwd_str)
                user_updated, _ = existing.change_password(new_hashed)
                await repo.update(user_updated)
                logger.info(f"✅ Updated superadmin password.")
                return

            logger.info("Creating new superadmin user...")
            
            # Hash password
            hashed_pwd_str = await password_service.hash_password(password_plain)
            
            # Create entity
            admin = AdminUser(
                email=Email(email_str),
                username=Username(username_str),
                password=HashedPassword(hashed_pwd_str),
                name="Super Admin",
                role=AdminRoleEnum.SUPERADMIN,
                is_active=True,
                created_by=None # System created
            )
            
            # Save
            created_admin = await repo.create(admin)
            logger.info(f"✅ Created superadmin user: {created_admin.email} (ID: {created_admin.id})")
            
            # UoW will auto-commit on exit

    except Exception as e:
        logger.error(f"❌ Failed to seed superadmin: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(seed_admin())
