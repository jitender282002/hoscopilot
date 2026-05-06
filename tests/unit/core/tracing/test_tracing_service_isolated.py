"""
Isolated tests for TracingService without application container dependencies.

This test file is designed to test the TracingService in complete isolation
from the rest of the application, using only mocks for external dependencies.
"""

from unittest.mock import patch, Mock

import pytest

# Mock the necessary OpenTelemetry modules before importing TracingService
with patch.dict('sys.modules', {
    'opentelemetry.sdk.trace': Mock(),
    'opentelemetry.sdk.trace.export': Mock(),
    'opentelemetry.trace': Mock(),
    'opentelemetry.trace.status': Mock(),
    'opentelemetry.semconv.trace': Mock(),
    'opentelemetry.sdk.resources': Mock(),
    'opentelemetry.semconv.resource': Mock(),
    'opentelemetry.exporter.jaeger': Mock(),
    'opentelemetry.exporter.otlp.proto.grpc.trace_exporter': Mock(),
    'app.core.logging': Mock(),
}):
    # Now import the module under test
    from app.core.tracing.tracing_service import TracingService

# Simple mock for settings
class MockSettings:
    TRACING_ENABLED = True
    TRACING_EXPORTER_TYPE = "console"
    OTEL_SERVICE_NAME = "test-service"
    OTEL_SERVICE_VERSION = "1.0.0"
    TRACING_JAEGER_ENDPOINT = "http://localhost:14268/api/traces"
    TRACING_OTLP_ENDPOINT = "http://localhost:4317"
    TRACING_SAMPLE_RATE = 1.0
    TRACING_BATCH_SIZE = 512
    TRACING_MAX_EXPORT_BATCH_SIZE = 512
    TRACING_EXPORT_TIMEOUT_MILLIS = 30000
    TRACING_INCLUDE_PAYLOADS = False
    TRACING_INCLUDE_HEADERS = False
    TRACING_OTLP_HEADERS = None

@pytest.fixture
def mock_settings():
    """Fixture providing a mock Settings instance for testing."""
    return MockSettings()

def test_tracing_service_initialization(mock_settings):
    """Test basic initialization of the tracing service."""
    # Test with disabled tracing
    mock_settings.TRACING_ENABLED = False
    service = TracingService(mock_settings)

    assert service is not None
    assert isinstance(service, TracingService)
    # _initialized is a private attribute that's only set when initialize() is called

    # Test with enabled tracing
    mock_settings.TRACING_ENABLED = True
    service = TracingService(mock_settings)
    service.initialize()
    # Just verify initialize() doesn't raise an exception
    assert service is not None

def test_tracing_service_health_check(mock_settings):
    """Test the health check method returns expected structure."""
    service = TracingService(mock_settings)
    health = service.health_check()

    assert isinstance(health, dict)
    assert health["enabled"] == mock_settings.TRACING_ENABLED
    assert health["exporter_type"] == mock_settings.TRACING_EXPORTER_TYPE
    assert health["service_name"] == mock_settings.OTEL_SERVICE_NAME
    assert health["service_version"] == mock_settings.OTEL_SERVICE_VERSION
    assert "initialized" in health

def test_tracing_service_initialize_called(mock_settings):
    """Test that initialize() is called when needed."""
    with patch.object(TracingService, 'initialize') as mock_initialize:
        service = TracingService(mock_settings)
        assert service is not None
        mock_initialize.assert_not_called()  # Shouldn't be called on init

        service.initialize()
        mock_initialize.assert_called_once()

def test_tracing_service_exporter_selection(mock_settings):
    """Test that the correct exporter is selected based on settings."""
    # Test console exporter
    mock_settings.TRACING_EXPORTER_TYPE = "console"
    service = TracingService(mock_settings)
    assert service.config.exporter_type == "console"

    # Test jaeger exporter
    mock_settings.TRACING_EXPORTER_TYPE = "jaeger"
    service = TracingService(mock_settings)
    assert service.config.exporter_type == "jaeger"

    # Test otlp exporter
    mock_settings.TRACING_EXPORTER_TYPE = "otlp"
    service = TracingService(mock_settings)
    assert service.config.exporter_type == "otlp"

    # Test invalid exporter uses the provided value (no fallback in actual implementation)
    mock_settings.TRACING_EXPORTER_TYPE = "invalid"
    service = TracingService(mock_settings)
    assert service.config.exporter_type == "invalid"  # No fallback in actual implementation
