"""Test endpoint for OpenTelemetry and Loguru integration."""

from fastapi import APIRouter
from loguru import logger
from opentelemetry import trace

router = APIRouter()


@router.get("/test-logging")
async def test_logging():
    """Test endpoint to verify OpenTelemetry and Loguru integration."""
    tracer = trace.get_tracer(__name__)
    
    with tracer.start_as_current_span("test_span") as span:
        logger.info("This is a test log message with trace context")
        logger.warning("This is a warning with trace context")
        logger.error("This is an error with trace context")
        
        span.set_attribute("test.attribute", "test_value")
        span.set_attribute("test.user", "integration_test")
        
        # Add an event to the span
        span.add_event("test_event", {"key": "value"})
        
        return {
            "status": "success",
            "trace_id": format(span.get_span_context().trace_id, "032x"),
            "span_id": format(span.get_span_context().span_id, "016x"),
            "message": "Check logs for trace_id and span_id correlation"
        }


@router.get("/test-nested-spans")
async def test_nested_spans():
    """Test nested spans with logging."""
    tracer = trace.get_tracer(__name__)
    
    with tracer.start_as_current_span("parent_span") as parent_span:
        logger.info("Starting parent span")
        
        with tracer.start_as_current_span("child_span_1") as child1:
            logger.info("In child span 1")
            child1.set_attribute("child", "1")
            
        with tracer.start_as_current_span("child_span_2") as child2:
            logger.info("In child span 2")
            child2.set_attribute("child", "2")
            logger.warning("Warning in child span 2")
            
        logger.info("Completed parent span")
        
        return {
            "status": "success",
            "trace_id": format(parent_span.get_span_context().trace_id, "032x"),
            "parent_span_id": format(parent_span.get_span_context().span_id, "016x"),
            "message": "Nested spans created with logging"
        }
