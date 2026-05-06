from unittest.mock import patch

import pytest

from app.core.config import Settings
from app.core.tracing.tracing_service import TracingService


@pytest.fixture
def settings():
    """Fixture providing a Settings instance for testing."""
    return Settings()

def test_tracing_service_initialization(settings):
    """Test basic initialization of the tracing service."""
    # Test with disabled tracing
    settings.TRACING_ENABLED = False
    tracing_service = TracingService(settings)
    assert tracing_service is not None
    assert isinstance(tracing_service, TracingService)
    assert not tracing_service._initialized

    # Test with enabled tracing and console exporter
    settings.TRACING_ENABLED = True
    settings.TRACING_EXPORTER_TYPE = "console"
    tracing_service = TracingService(settings)
    tracing_service.initialize()
    assert tracing_service._initialized

@patch('opentelemetry.sdk.trace.export.BatchSpanProcessor')
@patch('opentelemetry.sdk.trace.TracerProvider')
def test_tracing_service_jaeger_exporter(mock_tracer_provider, mock_processor, settings):
    """Test tracing service with Jaeger exporter."""
    settings.TRACING_ENABLED = True
    settings.TRACING_EXPORTER_TYPE = "jaeger"
    settings.TRACING_JAEGER_ENDPOINT = "http://localhost:14268/api/traces"

    tracing_service = TracingService(settings)
    tracing_service.initialize()
    assert tracing_service._initialized

@patch('opentelemetry.sdk.trace.export.BatchSpanProcessor')
@patch('opentelemetry.sdk.trace.TracerProvider')
def test_tracing_service_otlp_exporter(mock_tracer_provider, mock_processor, settings):
    """Test tracing service with OTLP exporter."""
    settings.TRACING_ENABLED = True
    settings.TRACING_EXPORTER_TYPE = "otlp"
    settings.TRACING_OTLP_ENDPOINT = "http://localhost:4317"

    tracing_service = TracingService(settings)
    tracing_service.initialize()
    assert tracing_service._initialized

def test_tracing_service_invalid_exporter(settings):
    """Test tracing service with invalid exporter type."""
    settings.TRACING_ENABLED = True
    settings.TRACING_EXPORTER_TYPE = "invalid"

    tracing_service = TracingService(settings)
    # Should fall back to console exporter without raising
    tracing_service.initialize()
    assert tracing_service._initialized

def test_tracing_service_health_check(settings):
    """Test the health check endpoint."""
    settings.TRACING_ENABLED = True
    tracing_service = TracingService(settings)
    health = tracing_service.health_check()

    assert isinstance(health, dict)
    assert "enabled" in health
    assert "exporter_type" in health
    assert "sample_rate" in health
    assert "service_name" in health
    assert "service_version" in health
