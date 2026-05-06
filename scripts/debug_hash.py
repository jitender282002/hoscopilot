import asyncio
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from app.bootstrap.application import ApplicationContainer
from app.core.config import get_settings
from loguru import logger

async def debug_hash():
    settings = get_settings()
    
    # Initialize container
    container = ApplicationContainer()
    container.config.from_dict(settings.model_dump())
    container.wire(packages=["app.presentation", "app.core"])

    # Get dependencies
    repo = container.admin_users_container.admin_user_repository()
    uow = container.unit_of_work()
    password_service = container.admin_users_container.unified_password_service()
    
    password_plain = "SuperAdmin1!"
    
    # 1. Test Generating and Verifying a new hash
    logger.info("--- TEST 1: New Hash ---")
    new_hash = await password_service.hash_password(password_plain)
    logger.info(f"Generated Hash: {new_hash}")
    
    is_valid = await password_service.verify_password(password_plain, new_hash)
    logger.info(f"Verification of new hash: {is_valid}")
    
    if not is_valid:
        logger.error("CRITICAL: Newly generated hash failed verification!")
    
    
    # 2. Test Fetching from DB and Verifying
    logger.info("--- TEST 2: DB Hash ---")
    async with uow:
        user = await repo.get_by_email("superadmin@acuron.ai")
        if not user:
            logger.error("User superadmin@acuron.ai not found in DB!")
            return

        logger.info(f"User found in DB. Stored Hash: {user.password.value}")
        
        # Verify
        db_valid = await password_service.verify_password(password_plain, user.password)
        logger.info(f"Verification of DB hash: {db_valid}")

        if not db_valid:
            logger.error("CRITICAL: DB hash failed verification!")
            
            # Analyze difference? (Not really possible with Argon2 salt)
            
if __name__ == "__main__":
    asyncio.run(debug_hash())
