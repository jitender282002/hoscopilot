import asyncio
import os
import sys

# Ensure app is in path
sys.path.append(os.getcwd())

from app.bootstrap.application import ApplicationContainer


async def main():
    try:
        container = ApplicationContainer()
        container.wire(modules=[__name__])

        # Initialize DB
        await container.init_resources()

        repository = container.admin_users_container.repository()

        print("Fetching Admin ID 1...")
        user = await repository.get_by_id(1)

        if user:
            print(
                f"✅ Found User: ID={user.id}, Email={user.email}, Role={user.role}, Active={user.is_active}"
            )
        else:
            print("❌ User ID 1 NOT FOUND in repository.")

    except Exception as e:
        print(f"❌ Exception: {e}")
    finally:
        # Cleanup if needed
        pass


if __name__ == "__main__":
    asyncio.run(main())
