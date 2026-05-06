"""Example Router Using Context-Based Authentication.

This demonstrates how to use the new middleware-based authentication
instead of per-route dependencies.
"""
from fastapi import APIRouter, Depends, Request

from app.core.auth import (
    get_current_user_from_request,
    require_authenticated_user,
    get_optional_current_user,
)
from app.core.middleware import get_current_user_from_context

router = APIRouter(prefix="/example", tags=["Example"])


@router.get("/public")
async def public_endpoint():
    """Public endpoint - no authentication required."""
    return {"message": "This is a public endpoint"}


@router.get("/optional-auth")
async def optional_auth_endpoint(
    current_user=Depends(get_optional_current_user)
):
    """Endpoint that works differently for authenticated vs unauthenticated users."""
    if current_user:
        return {
            "message": f"Hello, {current_user.username}!",
            "user_id": current_user.id,
            "role": current_user.role,
        }
    else:
        return {"message": "Hello, anonymous user!"}


@router.get("/authenticated")
async def authenticated_endpoint(
    current_user=Depends(require_authenticated_user)
):
    """Endpoint that requires authentication but no specific role."""
    return {
        "message": f"Hello, {current_user.username}!",
        "user_id": current_user.id,
        "role": current_user.role,
    }


@router.get("/from-request")
async def from_request_endpoint(request: Request):
    """Get current user directly from request state.

    This is the most efficient way if you just need to check if user exists.
    """
    current_user = get_current_user_from_request(request)

    if current_user:
        return {
            "message": "User found in request state",
            "user_id": current_user.id,
        }
    else:
        return {"message": "No user in request state"}


@router.get("/from-context")
async def from_context_endpoint():
    """Get current user from context variable.

    This works anywhere in the application, not just in route handlers.
    """
    current_user = get_current_user_from_context()

    if current_user:
        return {
            "message": "User found in context",
            "user_id": current_user.id,
        }
    else:
        return {"message": "No user in context"}


# Example: Using in a service or use case
class ExampleService:
    """Example service that can access current user from context."""

    def get_current_user_info(self):
        """Get current user info from context.

        This can be called from anywhere in the application,
        including use cases, services, repositories, etc.
        """
        current_user = get_current_user_from_context()

        if current_user:
            return {
                "user_id": current_user.id,
                "username": current_user.username,
                "role": current_user.role,
                "email": current_user.email,
            }
        else:
            return None


@router.get("/service-example")
async def service_example():
    """Example of using service that accesses context."""
    service = ExampleService()
    user_info = service.get_current_user_info()

    if user_info:
        return {
            "message": "Service retrieved user from context",
            "user_info": user_info,
        }
    else:
        return {"message": "No user available"}
