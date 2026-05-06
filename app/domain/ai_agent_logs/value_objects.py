"""Value objects for AI Agent Logs domain."""

from enum import Enum


class LogLevel(str, Enum):
    """Log level enumeration."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AgentType(str, Enum):
    """AI Agent type enumeration."""
    CHAT = "chat"
    ASSISTANT = "assistant"
    ANALYZER = "analyzer"
    CLASSIFIER = "classifier"
    GENERATOR = "generator"
    CUSTOM = "custom"
