"""
Tracing Middleware (Pure ASGI) for FastAPI
Avoids BaseHTTPMiddleware to prevent response buffering.
"""

from __future__ import annotations

import re
import time
from typing import Optional, Dict, Mapping
from urllib.parse import urlparse

from fastapi import Request
from opentelemetry import trace
from opentelemetry.semconv.trace import SpanAttributes
from opentelemetry.trace import SpanKind, Status, StatusCode
from opentelemetry.util.types import AttributeValue
from starlette.types import ASGIApp, Scope, Receive, Send

from .tracing_service import TracingService


class TracingMiddleware:
    """Pure ASGI Middleware for distributed tracing."""

    def __init__(
        self,
        app: ASGIApp,
        tracing_service: TracingService,
        excluded_paths: Optional[list[str]] = None,
        include_payload: bool = False,
        include_headers: bool = True,
    ) -> None:
        self.app = app
        self.tracing_service = tracing_service
        self.excluded_paths = excluded_paths or [
            "/health",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/favicon.ico",
        ]
        self.include_payload = include_payload
        self.include_headers = include_headers

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"]
        if self._should_exclude_path(path):
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        start_time = time.time()

        # Create span for HTTP request
        span_name = self._get_span_name(request)
        attributes = self._build_request_attributes(request)

        with self.tracing_service.create_span(
            name=span_name,
            kind=SpanKind.SERVER,
            attributes=attributes,
        ) as span:
            if span is None:
                await self.app(scope, receive, send)
                return

            async def send_wrapper(message):
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    duration_ms = (time.time() - start_time) * 1000
                    
                    # Log response attributes
                    span.set_attribute(SpanAttributes.HTTP_STATUS_CODE, status_code)
                    span.set_attribute("http.response_time_ms", duration_ms)
                    
                    if 200 <= status_code < 400:
                        span.set_status(Status(StatusCode.OK))
                    else:
                        span.set_status(Status(StatusCode.ERROR, f"HTTP {status_code}"))

                await send(message)

            try:
                await self.app(scope, receive, send_wrapper)
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                span.set_attribute("http.response_time_ms", duration_ms)
                self.tracing_service.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, str(e)))
                raise

    def _should_exclude_path(self, path: str) -> bool:
        return any(path.startswith(p) for p in self.excluded_paths)

    def _get_span_name(self, request: Request) -> str:
        method = request.method
        path = request.url.path
        if path.startswith("/api/v1/"):
            path = path.replace("/api/v1", "")
        
        uuid_re = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$")
        path_parts = path.strip("/").split("/")
        for i, part in enumerate(path_parts):
            if part.isdigit():
                path_parts[i] = "{id}"
            elif uuid_re.match(part):
                path_parts[i] = "{uuid}"
        return f"{method} /" + "/".join(path_parts)

    def _build_request_attributes(self, request: Request) -> Dict[str, AttributeValue]:
        attributes = {
            SpanAttributes.HTTP_METHOD: request.method,
            SpanAttributes.HTTP_URL: str(request.url),
            SpanAttributes.HTTP_SCHEME: request.url.scheme,
            SpanAttributes.HTTP_TARGET: request.url.path,
            SpanAttributes.HTTP_USER_AGENT: request.headers.get("user-agent", ""),
        }
        return attributes
