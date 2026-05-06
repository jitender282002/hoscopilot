# OpenTelemetry Verification Guide

## Overview
This document provides steps to verify that the OpenTelemetry implementation works correctly without introducing bugs.

## Verification Steps

### 1. Application Startup Verification

```bash
# Check for instrumentation warnings
uv run python -c "from app.main import app; print('App loads successfully')"
```

**Expected**: No "Attempting to instrument while already instrumented" warnings

### 2. Tracing Service Verification

```python
# Test tracing service initialization
from app.core.tracing.tracing_service import TracingService
from app.core.tracing.config import TracingConfig

config = TracingConfig(enabled=True, exporter_type="console")
service = TracingService(config)
print("Tracing service initialized successfully")
```

### 3. Login Flow Tracing Verification

```bash
# Test login endpoint with tracing
curl -X POST http://localhost:8000/api/v1/admin/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "test@example.com", "password": "TestPassword@123"}'
```

**Expected**: 
- Span "admin_login" created
- Attributes: user.identifier, request.ip, request.user_agent
- Status: OK or ERROR with appropriate description

### 4. Refresh Token Tracing Verification

```bash
# Test refresh token endpoint with tracing
curl -X POST http://localhost:8000/api/v1/admin/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "your_refresh_token_here"}'
```

**Expected**:
- Span "admin_refresh_tokens" created
- Attributes: token.type, user.id, user.email
- Status: OK or ERROR with appropriate description

## Monitoring and Log Checking

### 1. Console Exporter Logs
When using console exporter, check for:
```
Span {
    name: "admin_login",
    context: TraceId(...),
    attributes: {
        "user.identifier": "...",
        "request.ip": "...",
        "request.user_agent": "..."
    },
    status: Status(...),
    ...
}
```

### 2. Application Logs
Check for these log entries:
```
INFO - Distributed tracing initialized with console exporter
INFO - Automatic instrumentation configured
WARNING - Attempting to instrument while already instrumented (should NOT appear)
```

### 3. Error Handling Verification
Test error scenarios:
- Invalid credentials: Should set span status to ERROR
- Inactive admin: Should set span status to ERROR
- Invalid refresh token: Should set span status to ERROR

## Potential Issues and Solutions

### 1. Memory Leaks
**Issue**: Spans not properly closed
**Check**: Monitor memory usage during high load
**Solution**: Ensure all spans use context managers (`with` statements)

### 2. Performance Impact
**Issue**: Tracing overhead
**Check**: Monitor response times
**Solution**: Use sampling (e.g., 0.1 for 10% sampling)

### 3. Sensitive Data Exposure
**Issue**: Tracing capturing sensitive data
**Check**: Review span attributes for PII
**Solution**: Disable payload capture in production

## Automated Tests

### 1. Unit Test for Tracing
```python
import pytest
from opentelemetry import trace

def test_login_tracing():
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span("test_login") as span:
        span.set_attribute("test", "value")
        assert span.is_recording()
```

### 2. Integration Test for Login Flow
```python
async def test_login_with_tracing():
    # Make login request
    # Check that span was created
    # Verify span attributes
    pass
```

## Production Checklist

- [ ] No instrumentation warnings in logs
- [ ] Spans are created for login and refresh flows
- [ ] Error conditions set appropriate span status
- [ ] No sensitive data in span attributes
- [ ] Sampling configured appropriately
- [ ] Exporter configured for production (Jaeger/OTLP)
- [ ] Performance impact is minimal (<5% overhead)

## Troubleshooting

### Issue: "Attempting to instrument while already instrumented"
**Cause**: Multiple initialization calls
**Solution**: Fixed with `is_instrumented_by_opentelemetry` checks

### Issue: Missing spans
**Cause**: Tracer not properly initialized
**Solution**: Verify tracing service is initialized before use

### Issue: No attributes in spans
**Cause**: Span context not properly propagated
**Solution**: Ensure async context managers are used correctly

## Log Locations

- Application logs: `logs/app.log`
- Tracing logs: Check configured exporter output
- Error logs: `logs/error.log`

## Performance Monitoring

Monitor these metrics:
- Span creation rate
- Span export latency
- Memory usage
- Response time impact
