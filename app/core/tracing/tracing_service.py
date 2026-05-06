"""
Distributed Tracing Service with OpenTelemetry
- Automatic instrumentation setup
- Multiple exporter support (Jaeger, OTLP, Console)
- Sampling configuration
- Performance monitoring
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from threading import Lock
from typing import Any, Dict, Optional

from loguru import logger as loguru_logger

logger = loguru_logger
from opentelemetry import trace, baggage
from opentelemetry.exporter.jaeger.proto.grpc import JaegerExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.semconv.resource import ResourceAttributes
from opentelemetry.trace import SpanKind, Status, StatusCode
from opentelemetry.util.types import AttributeValue

from app.core.config import Settings


@dataclass
class TraceConfig:
    """Configuration for distributed tracing."""

    service_name: str
    service_version: str
    enabled: bool
    exporter_type: str
    sample_rate: float
    batch_size: int
    max_export_batch_size: int
    export_timeout_millis: int
    include_payloads: bool
    include_headers: bool
    jaeger_endpoint: Optional[str] = None
    otlp_endpoint: Optional[str] = None
    otlp_headers: Optional[Dict[str, str]] = None


class TracingService:
    """
    Production-ready distributed tracing service with OpenTelemetry.

    Features:
    - Automatic FastAPI, SQLAlchemy, Redis instrumentation
    - Multiple exporter support (Jaeger, OTLP, Console)
    - Configurable sampling
    - Span context management
    - Performance monitoring
    - Error tracking
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.config = self._build_config()
        self.tracer_provider: Optional[TracerProvider] = None
        self._initialized = False

    def _build_config(self) -> TraceConfig:
        """Build tracing configuration from settings.

        Uses OTEL_* environment variables as primary source, with TRACING_* as fallback
        for backward compatibility.
        """
        return TraceConfig(
            service_name=getattr(self.settings, "OTEL_SERVICE_NAME", "acuron-be"),
            service_version=getattr(self.settings, "OTEL_SERVICE_VERSION", "1.0.0"),
            enabled=getattr(self.settings, "TRACING_ENABLED", True),
            exporter_type=getattr(self.settings, "TRACING_EXPORTER_TYPE", "console"),
            sample_rate=float(getattr(self.settings, "TRACING_SAMPLE_RATE", 1.0)),
            batch_size=int(getattr(self.settings, "TRACING_BATCH_SIZE", 512)),
            max_export_batch_size=int(
                getattr(self.settings, "TRACING_MAX_EXPORT_BATCH_SIZE", 512)
            ),
            export_timeout_millis=int(
                getattr(self.settings, "TRACING_EXPORT_TIMEOUT_MILLIS", 30000)
            ),
            include_payloads=bool(
                getattr(self.settings, "TRACING_INCLUDE_PAYLOADS", False)
            ),
            include_headers=bool(
                getattr(self.settings, "TRACING_INCLUDE_HEADERS", False)
            ),
            jaeger_endpoint=getattr(self.settings, "TRACING_JAEGER_ENDPOINT", None),
            otlp_endpoint=getattr(
                self.settings,
                "OTEL_EXPORTER_OTLP_ENDPOINT",
                getattr(
                    self.settings, "TRACING_OTLP_ENDPOINT", "http://localhost:4317"
                ),
            ),
            otlp_headers=getattr(self.settings, "TRACING_OTLP_HEADERS", None),
        )

    def is_initialized(self) -> bool:
        """Check if the service has been initialized."""
        return self._initialized

    def initialize(self) -> None:
        """Initialize OpenTelemetry tracing."""
        if self._initialized:
            loguru_logger.debug("Tracing service already initialized")
            return

        if not self.config.enabled:
            loguru_logger.debug("Tracing is disabled")
            return

        try:
            # Check if already initialized globally
            current_provider = trace.get_tracer_provider()
            if (
                current_provider is not None
                and current_provider is not trace.ProxyTracerProvider()
            ):
                loguru_logger.warning("Tracing already initialized by another provider")
                self.tracer_provider = current_provider
                self._initialized = True
                return

            # Create resource
            resource = Resource.create(
                attributes={
                    ResourceAttributes.SERVICE_NAME: self.config.service_name,
                    ResourceAttributes.SERVICE_VERSION: self.config.service_version,
                    ResourceAttributes.DEPLOYMENT_ENVIRONMENT: self.settings.ENV,
                }
            )

            # Create tracer provider
            self.tracer_provider = TracerProvider(resource=resource)

            # Configure sampling
            if self.config.sample_rate < 1.0:
                from opentelemetry.sdk.trace.sampling import TraceIdRatioBasedSampler

                self.tracer_provider.sampler = TraceIdRatioBasedSampler(
                    self.config.sample_rate
                )

            # Set global tracer provider
            trace.set_tracer_provider(self.tracer_provider)

            # Configure exporter
            exporter = self._create_exporter()
            if exporter:
                span_processor = BatchSpanProcessor(
                    span_exporter=exporter,
                    max_export_batch_size=self.config.max_export_batch_size,
                    max_queue_size=self.config.batch_size
                    * 2,  # Larger queue to handle bursts
                    export_timeout_millis=self.config.export_timeout_millis,
                )
                self.tracer_provider.add_span_processor(span_processor)

            # Configure automatic instrumentation
            self._setup_instrumentation()

            self._initialized = True
            loguru_logger.info(
                f"Distributed tracing initialized with {self.config.exporter_type} exporter"
            )

        except Exception as e:
            loguru_logger.error(f"Failed to initialize tracing: {e}", exc_info=True)
            # Continue without tracing rather than crash the application

    def _create_exporter(self):
        """Create appropriate span exporter based on configuration."""
        try:
            if self.config.exporter_type == "jaeger":
                if not self.config.jaeger_endpoint:
                    loguru_logger.warning(
                        "Jaeger endpoint not configured, falling back to console exporter"
                    )
                    return self._create_console_exporter()

                # For Jaeger gRPC, the endpoint should be in the format 'host:port'
                endpoint = self.config.jaeger_endpoint
                if endpoint.startswith(("http://", "https://")):
                    from urllib.parse import urlparse

                    parsed = urlparse(endpoint)
                    endpoint = f"{parsed.hostname}:{parsed.port or 14250}"

                loguru_logger.info(
                    f"Initializing Jaeger exporter with endpoint: {endpoint}"
                )
                return JaegerExporter(
                    collector_endpoint=endpoint,
                    insecure=True,  # For development only
                )

            elif self.config.exporter_type == "otlp":
                if not self.config.otlp_endpoint:
                    loguru_logger.warning(
                        "OTLP endpoint not configured, falling back to console exporter"
                    )
                    return self._create_console_exporter()

                loguru_logger.info(
                    f"Initializing OTLP exporter with endpoint: {self.config.otlp_endpoint}"
                )
                return OTLPSpanExporter(
                    endpoint=self.config.otlp_endpoint,
                    insecure=True,  # For development only
                    headers=self.config.otlp_headers,
                    timeout=5,  # 5 second timeout
                )

            elif self.config.exporter_type == "console":
                return self._create_console_exporter()

            else:
                logger.warning(
                    f"Unknown exporter type: {self.config.exporter_type}, falling back to console"
                )
                return self._create_console_exporter()

        except Exception as e:
            logger.error(
                f"Failed to create {self.config.exporter_type} exporter: {e}",
                exc_info=True,
            )
            logger.warning("Falling back to console exporter")
            return self._create_console_exporter()

    def _create_console_exporter(self):
        """Create console exporter for development."""
        from opentelemetry.sdk.trace.export import ConsoleSpanExporter

        return ConsoleSpanExporter()

    def _setup_instrumentation(self) -> None:
        """Setup automatic instrumentation for common libraries."""
        try:
            # FastAPI instrumentation
            fastapi_instrumentor = FastAPIInstrumentor()
            # Check if already instrumented to avoid warnings
            if not fastapi_instrumentor.is_instrumented_by_opentelemetry:
                # Exclude health checks and documentation endpoints
                excluded_urls = "/health,/metrics,/docs,/redoc,/openapi.json"
                fastapi_instrumentor.instrument(
                    tracer_provider=self.tracer_provider,
                    excluded_urls=excluded_urls,
                    # Disable header/payload capture by default to avoid type warnings
                    # These can be enabled via config if needed
                    server_request_hook=None
                    if not self.config.include_payloads
                    else self._server_request_hook,
                    client_request_hook=None
                    if not self.config.include_payloads
                    else self._client_request_hook,
                    client_response_hook=None
                    if not self.config.include_payloads
                    else self._client_response_hook,
                )

            # SQLAlchemy instrumentation with enhanced options
            sqlalchemy_instrumentor = SQLAlchemyInstrumentor()
            if not sqlalchemy_instrumentor.is_instrumented_by_opentelemetry:
                sqlalchemy_instrumentor.instrument(
                    tracer_provider=self.tracer_provider,
                    enable_commenter=True,  # Add SQL comments with trace context
                    record_sql_parameters=self.config.include_payloads,
                )

            # Redis instrumentation with enhanced options
            redis_instrumentor = RedisInstrumentor()
            if not redis_instrumentor.is_instrumented_by_opentelemetry:
                redis_instrumentor.instrument(
                    tracer_provider=self.tracer_provider,
                    request_hook=self._redis_request_hook
                    if self.config.include_payloads
                    else None,
                    response_hook=self._redis_response_hook
                    if self.config.include_payloads
                    else None,
                )

            # Logging instrumentation - already handled in logging.py
            logger.info(
                "Automatic instrumentation configured",
                extra={
                    "tracing_enabled": self.config.enabled,
                    "exporter_type": self.config.exporter_type,
                    "sample_rate": self.config.sample_rate,
                    "include_payloads": self.config.include_payloads,
                    "include_headers": self.config.include_headers,
                },
            )

        except Exception as e:
            logger.error(f"Failed to setup instrumentation: {e}", exc_info=True)
            # Don't raise to allow application to start without tracing

    def _server_request_hook(self, span: trace.Span, scope: dict):
        """Hook for FastAPI server request instrumentation."""
        if not span or not span.is_recording():
            return

        # Add HTTP request details
        if scope and "path" in scope:
            span.set_attribute("http.route", scope.get("path"))

        if self.config.include_headers and "headers" in scope:
            headers = {
                k.decode("utf-8"): v.decode("utf-8")
                for k, v in scope.get("headers", [])
            }
            span.set_attribute("http.request.headers", str(headers))

    def _client_request_hook(self, span: trace.Span, scope: dict):
        """Hook for FastAPI client request instrumentation."""
        if not span or not span.is_recording():
            return

        if self.config.include_headers and "headers" in scope:
            headers = {k: str(v) for k, v in scope.get("headers", {}).items()}
            span.set_attribute("http.client.request.headers", str(headers))

    def _client_response_hook(self, span: trace.Span, message: dict):
        """Hook for FastAPI client response instrumentation."""
        if not span or not span.is_recording():
            return

        if self.config.include_headers and "headers" in message:
            headers = {
                k.decode("utf-8"): v.decode("utf-8")
                for k, v in message.get("headers", [])
            }
            span.set_attribute("http.client.response.headers", str(headers))

    def _redis_request_hook(self, span: trace.Span, instance, args, kwargs):
        """Hook for Redis request instrumentation."""
        if not span or not span.is_recording() or not self.config.include_payloads:
            return

        if args and len(args) > 0:
            command = args[0] if args else ""
            span.set_attribute("db.redis.command", command)
            if len(args) > 1:
                span.set_attribute("db.redis.args", str(args[1:]))

    def _redis_response_hook(self, span: trace.Span, instance, response):
        """Hook for Redis response instrumentation."""
        if not span or not span.is_recording() or not self.config.include_payloads:
            return

        if response is not None:
            span.set_attribute("db.redis.response", str(response))

    def get_tracer(self, name: str = __name__) -> trace.Tracer:
        """Get tracer instance."""
        return trace.get_tracer(name)

    @contextmanager
    def create_span(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        attributes: Optional[Dict[str, AttributeValue]] = None,
        record_exception: bool = True,
    ):
        """Create a span with automatic context management.

        Args:
            name: Name of the span
            kind: Span kind (SERVER, CLIENT, etc.)
            attributes: Initial span attributes
            record_exception: Whether to automatically record exceptions

        Yields:
            The created span

        Example:
            with tracing_service.create_span("my_operation") as span:
                # Your code here
                span.set_attribute("custom.attribute", "value")
        """
        if not self._initialized:
            yield None
            return

        tracer = self.get_tracer()
        with tracer.start_as_current_span(
            name, kind=kind, attributes=attributes
        ) as span:
            try:
                # Add span context to logs
                with loguru_logger.contextualize(
                    trace_id=format(span.get_span_context().trace_id, "032x")
                    if span.get_span_context().is_valid
                    else "0" * 32,
                    span_id=format(span.get_span_context().span_id, "016x")
                    if span.get_span_context().is_valid
                    else "0" * 16,
                ):
                    yield span
            except Exception as e:
                if record_exception and span.is_recording():
                    span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                raise

    def set_span_attribute(self, key: str, value: AttributeValue) -> None:
        """Set attribute on current span."""
        if not self._initialized:
            return

        span = trace.get_current_span()
        if span:
            span.set_attribute(key, value)

    def set_span_status(self, status: StatusCode, description: str = "") -> None:
        """Set status on current span."""
        if not self._initialized:
            return

        span = trace.get_current_span()
        if span:
            span.set_status(Status(status, description))

    def add_span_event(
        self, name: str, attributes: Optional[Dict[str, AttributeValue]] = None
    ) -> None:
        """Add event to current span."""
        if not self._initialized:
            return

        span = trace.get_current_span()
        if span:
            span.add_event(name, attributes or {})

    def record_exception(self, exception: Exception) -> None:
        """Record exception on current span."""
        if not self._initialized:
            return

        span = trace.get_current_span()
        if span:
            span.record_exception(exception)

    def get_trace_id(self) -> Optional[str]:
        """Get current trace ID."""
        if not self._initialized:
            return None

        span = trace.get_current_span()
        if span:
            return format(span.get_span_context().trace_id, "032x")
        return None

    def get_span_id(self) -> Optional[str]:
        """Get current span ID."""
        if not self._initialized:
            return None

        span = trace.get_current_span()
        if span:
            return format(span.get_span_context().span_id, "016x")
        return None

    def add_baggage(self, key: str, value: str) -> None:
        """Add baggage to current context."""
        if self._initialized:
            baggage.set_baggage(key, value)

    def get_baggage(self, key: str) -> Optional[str]:
        """Get baggage value from current context."""
        if self._initialized:
            return baggage.get_baggage(key)
        return None

    def shutdown(self) -> None:
        """Shutdown tracing service."""
        if self.tracer_provider and self._initialized:
            try:
                self.tracer_provider.force_flush()
                self.tracer_provider.shutdown()
                logger.info("Distributed tracing shutdown completed")
            except Exception as e:
                logger.error(f"Error during tracing shutdown: {e}")
            finally:
                self._initialized = False

    def health_check(self) -> Dict[str, Any]:
        """Perform health check on tracing service."""
        return {
            "initialized": self._initialized,
            "enabled": self.config.enabled,
            "exporter_type": self.config.exporter_type,
            "sample_rate": self.config.sample_rate,
            "service_name": self.config.service_name,
            "service_version": self.config.service_version,
        }


# Global tracing service instance and lock
_tracing_service: Optional[TracingService] = None
_tracing_service_lock = Lock()


def get_tracing_service(settings: Settings) -> TracingService:
    """Get thread-safe singleton tracing service instance."""
    global _tracing_service

    if _tracing_service is None:
        with _tracing_service_lock:
            # Double-checked locking pattern
            if _tracing_service is None:
                _tracing_service = TracingService(settings)

    return _tracing_service
