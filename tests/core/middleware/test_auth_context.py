
from unittest.mock import Mock, AsyncMock, patch

import pytest
from fastapi import Request

from app.core.auth.models import CurrentUser
from app.core.middleware.auth_context import (
    AuthContextMiddleware,
    current_user_context
)


@pytest.mark.asyncio
async def test_auth_context_initialization():
    """Test initial state of current_user_context."""
    # Reset context
    token = current_user_context.set(None)
    try:
        ctx = current_user_context.get()
        assert ctx is None
    finally:
        current_user_context.reset(token)

@pytest.mark.asyncio
async def test_auth_middleware_happy_path():
    """Test middleware processes valid auth token."""
    app = AsyncMock()
    middleware = AuthContextMiddleware(app)

    # Mock request and container structure
    mock_request = Mock(spec=Request)
    mock_request.headers = {"Authorization": "Bearer valid.token"}
    mock_request.url.path = "/test"

    # Mock container
    mock_jwt_service = AsyncMock()
    mock_jwt_service.decode_token_async.return_value = {
        "sub": "user_123",
        "role": "admin",
        "exp": 9999999999
    }

    mock_container = Mock()
    mock_container.security_container.jwt_service.return_value = mock_jwt_service
    mock_request.app.state.container = mock_container

    # Create request.state mock
    mock_request.state = Mock()

    captured_user = None
    async def mock_call_next(req):
        nonlocal captured_user
        captured_user = current_user_context.get()
        return Mock()

    with patch("app.core.auth.models.CurrentUser.from_token_payload") as mock_from_payload:
        mock_user = Mock(spec=CurrentUser)
        mock_user.id = "user_123"
        mock_user.role = "admin"
        mock_from_payload.return_value = mock_user

        await middleware.dispatch(mock_request, mock_call_next)

        assert captured_user is not None
        assert captured_user.id == "user_123"
        # Verify call_next was called
        # Verify context is cleared (we can't verify clearing easily in async test without scope checks,
        # but usage of call_next implies flow)

@pytest.mark.asyncio
async def test_auth_middleware_no_header():
    """Test middleware processes request with no auth header."""
    app = AsyncMock()
    middleware = AuthContextMiddleware(app)

    mock_request = Mock(spec=Request)
    mock_request.headers = {}
    mock_request.state = Mock()

    captured_user = "initial_value" # Sentinel
    async def mock_call_next(req):
        nonlocal captured_user
        captured_user = current_user_context.get()
        return Mock()

    await middleware.dispatch(mock_request, mock_call_next)

    assert captured_user is None

@pytest.mark.asyncio
async def test_auth_middleware_invalid_token():
    """Test middleware processes invalid token."""
    app = AsyncMock()
    middleware = AuthContextMiddleware(app)

    mock_request = Mock(spec=Request)
    mock_request.headers = {"Authorization": "Bearer bad.token"}
    mock_request.url.path = "/test"
    mock_request.state = Mock()

    mock_jwt_service = AsyncMock()
    mock_jwt_service.decode_token_async.side_effect = Exception("Invalid token")

    mock_container = Mock()
    mock_container.security_container.jwt_service.return_value = mock_jwt_service
    mock_request.app.state.container = mock_container

    captured_user = "initial_value"
    async def mock_call_next(req):
        nonlocal captured_user
        captured_user = current_user_context.get()
        return Mock()

    await middleware.dispatch(mock_request, mock_call_next)

    assert captured_user is None
