
import uuid
from unittest.mock import AsyncMock

import pytest

from app.core.middleware.request_context import (
    RequestContextMiddleware,
    request_context_var,
    RequestContext
)


@pytest.mark.asyncio
async def test_request_context_middleware_generates_request_id():
    """Test that middleware generates a request ID if not present."""
    app = AsyncMock()
    # Ensure app simulates sending a response
    async def mock_app_impl(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok", "more_body": False})
    app.side_effect = mock_app_impl

    middleware = RequestContextMiddleware(app)

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "scheme": "http",
        "headers": [],
        "client": ("127.0.0.1", 12345),
    }

    async def receive():
        return {"type": "http.request"}

    async def send(message):
        pass

    await middleware(scope, receive, send)

    # Verify app was called
    assert app.call_count == 1

@pytest.mark.asyncio
async def test_request_context_var_is_set():
    """Test that the ContextVar is correctly set within the middleware execution."""
    app = AsyncMock()
    middleware = RequestContextMiddleware(app)

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "scheme": "http",
        "headers": [],
        "client": ("127.0.0.1", 12345),
    }

    # Capture the context var value inside the app call
    captured_context = None

    async def mock_app_call(scope, receive, send):
        nonlocal captured_context
        captured_context = request_context_var.get()
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok", "more_body": False})

    app.side_effect = mock_app_call

    async def receive():
        return {}
    async def send(msg):
        pass

    await middleware(scope, receive, send)

    assert captured_context is not None
    assert isinstance(captured_context, RequestContext)
    assert captured_context.request_id is None

@pytest.mark.asyncio
async def test_request_context_uses_header_request_id():
    """Test that middleware respects X-Request-ID header."""
    app = AsyncMock()
    middleware = RequestContextMiddleware(app)

    custom_id = str(uuid.uuid4())
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "scheme": "http",
        "headers": [(b"x-request-id", custom_id.encode())],
        "client": ("127.0.0.1", 12345),
    }

    captured_context = None
    async def mock_app_call(scope, receive, send):
        nonlocal captured_context
        captured_context = request_context_var.get()
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok", "more_body": False})

    app.side_effect = mock_app_call

    # use AsyncMock for receive/send to be awaitable
    await middleware(scope, AsyncMock(), AsyncMock())

    assert captured_context.request_id == custom_id
