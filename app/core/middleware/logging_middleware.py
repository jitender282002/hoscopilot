"""Middleware for enhanced request/response logging with OpenTelemetry context."""
import time
from typing import Dict, Any

from fastapi import Request
from loguru import logger
from opentelemetry import trace
from starlette.types import ASGIApp, Scope, Receive, Send


class LoggingMiddleware:
    """Pure ASGI Middleware for enhanced request/response logging.
    
    Avoids BaseHTTPMiddleware to prevent response buffering, which breaks streaming.
    """

    def __init__(self, app: ASGIApp, include_payload: bool = False):
        self.app = app
        self.include_payload = include_payload

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        
        # Get trace context
        span = trace.get_current_span()
        trace_id = format(span.get_span_context().trace_id, "032x") if span and span.get_span_context().is_valid else "0" * 32
        span_id = format(span.get_span_context().span_id, "016x") if span and span.get_span_context().is_valid else "0" * 16

        # Prepare request context
        request_context: Dict[str, Any] = {
            "method": request.method,
            "url": str(request.url),
            "path": request.url.path,
            "query_params": dict(request.query_params),
            "client": request.client.host if request.client else None,
            "trace_id": trace_id,
            "span_id": span_id,
        }

        # Log request start
        logger.bind(request=request_context).info("Request started")

        start_time = time.time()

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_code = message["status"]
                process_time = time.time() - start_time
                
                response_context = {
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "trace_id": trace_id,
                    "span_id": span_id,
                    "process_time": process_time,
                }
                logger.bind(request=response_context).info("Request completed")
            
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as e:
            error_context = {
                "method": request.method,
                "path": request.url.path,
                "error": str(e),
                "trace_id": trace_id,
                "span_id": span_id,
            }
            logger.opt(exception=e).bind(request=error_context).error("Request failed")
            raise
