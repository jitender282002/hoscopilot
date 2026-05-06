from __future__ import annotations

from contextvars import ContextVar
from datetime import datetime
from typing import Optional, Callable, Awaitable

from device_detector import DeviceDetector
from fastapi import Request
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.types import AcuronFastAPI


class DeviceInfo(BaseModel):
    type: Optional[str] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    os: Optional[str] = None
    os_version: Optional[str] = None
    is_bot: bool = False


class RequestContext(BaseModel):
    device: Optional[DeviceInfo] = None
    ip: Optional[str] = None
    ua: Optional[str] = None
    request_id: Optional[str] = None
    method: Optional[str] = None
    path: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


request_context_var: ContextVar[Optional[RequestContext]] = ContextVar(
    "request_context", default=None
)


class RequestContextMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: AcuronFastAPI):
        super().__init__(app)

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable]
    ):
        ua: str = request.headers.get("user-agent", "") or ""
        parsed = DeviceDetector(ua).parse()

        device_info = DeviceInfo(
            type=parsed.device_type(),
            brand=parsed.device_brand(),
            model=parsed.device_model(),
            os=parsed.os_name(),
            os_version=parsed.os_version(),
            is_bot=parsed.is_bot(),
        )

        context = RequestContext(
            ip=request.client.host,
            ua=ua,
            device=device_info,
            request_id=request.headers.get("x-request-id"),
            method=request.method,
            path=request.url.path,
        )

        request_context_var.set(context)

        response = await call_next(request)
        return response
