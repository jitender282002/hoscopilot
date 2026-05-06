import inspect
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from loguru import logger as loguru_logger
from opentelemetry import trace
from opentelemetry.trace.span import TraceFlags


class InterceptHandler(logging.Handler):
    """Intercepts standard logging and redirects to Loguru"""

    def emit(self, record: logging.LogRecord) -> None:
        # Get corresponding Loguru level if it exists
        try:
            level = loguru_logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated
        frame = inspect.currentframe()
        depth = 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        loguru_logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def add_trace_context(record):
    """Add OpenTelemetry trace context to log record."""
    span = trace.get_current_span()
    if span and span.get_span_context().is_valid:
        record["extra"]["trace_id"] = format(span.get_span_context().trace_id, "032x")
        record["extra"]["span_id"] = format(span.get_span_context().span_id, "016x")
        record["extra"]["trace_flags"] = (
            "01" if span.get_span_context().trace_flags & TraceFlags.SAMPLED else "00"
        )
    else:
        record["extra"]["trace_id"] = "0" * 32
        record["extra"]["span_id"] = "0" * 16
        record["extra"]["trace_flags"] = "00"
    return record


# Common log format with proper timestamp handling
log_format = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>"
)


def format_with_trace(record):
    """Format log record with OpenTelemetry trace context."""
    if "trace_id" not in record["extra"]:
        record = add_trace_context(record)

    # Ensure timestamp is always available in the record
    if "time" not in record:
        record["time"] = datetime.now()
    # Convert time to string to avoid serialization issues
    record["extra"]["timestamp"] = record["time"].isoformat()

    # Check if trace_id is valid (not all zeros)
    trace_id = record["extra"].get("trace_id", "0" * 32)
    span_id = record["extra"].get("span_id", "0" * 16)

    trace_info = ""
    if trace_id != "0" * 32:
        trace_info = (
            f" | <magenta>trace_id={trace_id}</magenta> <blue>span_id={span_id}</blue>"
        )

    return log_format + trace_info + "\n"


def json_formatter(record: Dict[str, Any]) -> str:
    """Custom JSON formatter with enhanced context."""
    if "trace_id" not in record["extra"]:
        record = add_trace_context(record)

    # Get request context if available
    request_context = record.get("extra", {}).get("request", {})

    # Safely get timestamp, handling different possible field names
    time_value = record.get(
        "time", record.get("extra", {}).get("timestamp", datetime.now())
    )
    timestamp = (
        time_value.isoformat() if hasattr(time_value, "isoformat") else str(time_value)
    )

    log_entry = {
        "timestamp": timestamp,
        "level": record.get("level", {}).name
        if hasattr(record.get("level"), "name")
        else "INFO",
        "logger": record.get("name", ""),
        "function": record.get("function", ""),
        "line": record.get("line", 0),
        "message": record.get("message", ""),
        "trace_id": record.get("extra", {}).get("trace_id", "0" * 32),
        "span_id": record.get("extra", {}).get("span_id", "0" * 16),
        "trace_flags": record.get("extra", {}).get("trace_flags", "00"),
        "process": record.get("process", {}).id
        if hasattr(record.get("process"), "id")
        else 0,
        "thread": record.get("thread", {}).id
        if hasattr(record.get("thread"), "id")
        else 0,
        "module": record.get("module", ""),
    }

    # Add file information if available
    if hasattr(record.get("file"), "name"):
        log_entry["file"] = record["file"].name
        if hasattr(record["file"], "path"):
            log_entry["path"] = str(record["file"].path)

    # Add request context if available
    if request_context:
        log_entry["request"] = request_context

    # Loguru expects a format string, so we must escape braces in the JSON output
    # to prevent Loguru from trying to interpret fields like {"timestamp": ...} as keys.
    return (
        json.dumps(log_entry, default=str).replace("{", "{{").replace("}", "}}") + "\n"
    )


def setup_logging(
    debug: bool = False,
    log_level: str = "INFO",
    log_dir: Optional[str] = None,
    max_size_mb: int = 100,
    retention_days: int = 30,
) -> None:
    """Configure Loguru logging with OpenTelemetry integration.

    Args:
        debug: Enable debug mode with more verbose output
        log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory to store log files (None for no file output)
        max_size_mb: Maximum size of log files in MB before rotation
        retention_days: Number of days to keep log files
    """
    # Remove default Loguru handlers
    loguru_logger.remove()

    # Determine console format based on debug mode
    # In debug/dev, use a readable format with trace info if available
    # In prod, we typically want structured (JSON) logging for aggregation
    if debug:
        console_format = format_with_trace
    else:
        # Simple format for non-debug console to match Uvicorn style but adding trace_id
        console_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{line}</cyan> | "
            "{extra[trace_id]} | "
            "<level>{message}</level>\n"
        )
        # We need to make sure trace_id exists in extra, so we wrap via filter/patch
        # but format_with_trace handles that logic better. Let's stick to format_with_trace
        # but simplify it if needed. Actually format_with_trace is fine.
        console_format = format_with_trace

    # Configure console handler (stderr)
    loguru_logger.add(
        sys.stderr,
        format=console_format,
        level="DEBUG" if debug else log_level,
        colorize=True,
        backtrace=True,  # Always useful for app exceptions
        diagnose=debug,
        enqueue=True,
    )

    # Configure file handler if log_dir is provided (JSON structured)
    if log_dir:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        log_file = log_path / f"acuron-{datetime.now().strftime('%Y%m%d')}.log"

        try:
            loguru_logger.add(
                str(log_file),
                rotation=f"{max_size_mb} MB",
                retention=f"{retention_days} days",
                compression="zip",
                format=json_formatter,
                level=log_level,
                enqueue=True,
                backtrace=True,
                diagnose=debug,
            )
        except (PermissionError, OSError) as e:
            # Fallback to console if we can't write to the log file (e.g. Docker permissions)
            loguru_logger.warning(f"Failed to setup file logging at {log_file}: {e}")
            loguru_logger.warning("Continuing with console logging only.")

    # NOTE: We intentionally do NOT hijack standard logging (logging.basicConfig) or
    # explicitly silence "noisy" loggers like uvicorn/fastapi here.
    # This prevents swallowing startup messages and errors.
    # Uvicorn controls its own logging configuration. Our LoggingMiddleware/TracingService
    # handles application-level observation.

    # Configure OpenTelemetry logging integration
    try:
        from opentelemetry.instrumentation.logging import LoggingInstrumentor

        # This adds trace_id to standard python logging records if they happen
        LoggingInstrumentor().instrument(set_logging_format=False)

    except ImportError:
        pass
    except Exception:
        # Non-critical failure
        pass

    # Log configuration
    loguru_logger.bind(
        log_level=log_level, log_dir=str(log_dir) if log_dir else None, debug=debug
    ).info("Logging configured (Safe Mode)")


# Export a clean logger instance
logger = loguru_logger
