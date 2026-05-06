import os
import re
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, TypeVar, Literal, Dict, Any, Union

from pydantic import (
    Field,
    model_validator,
    field_validator,
    computed_field,
    SecretStr,
    EmailStr,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

# Type variable for Settings class
T = TypeVar("T", bound="Settings")


class Settings(BaseSettings):
    """Application settings with Pydantic v2 configuration.

    Environment variables are automatically loaded with the following precedence:
    1. Environment variables (with ACURON_ prefix)
    2. .env file
    3. Default values
    """

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
        env_nested_delimiter="__",
    )

    # --- Application Settings ---
    PROJECT_NAME: str = Field(
        "acuron.ai API's",
        description="Name of the application",
        min_length=1,
        max_length=100,
    )
    VERSION: str = Field("1.0.0", description="API version")
    DEBUG: bool = Field(False, description="Enable debug mode")
    ENV: str = Field(
        "development",
        description="Runtime environment (development, staging, production)",
        pattern="^(development|staging|production)$",
    )
    HOST: str = Field("0.0.0.0", description="Host to bind the application to")
    PORT: int = Field(
        8000, description="Port to run the application on", gt=0, lt=65536
    )
    RELOAD: bool = Field(True, description="Enable auto-reload in development")

    # --- Security Settings ---
    SECRET_KEY: SecretStr = Field(
        "your-secret-key-change-in-production",
        description="Secret key for cryptographic operations",
    )
    OPENAI_API_KEY: Optional[SecretStr] = Field(
        None, description="OpenAI API Key for fallback NLP tasks"
    )
    # --- Amazon Bedrock Fallback ---
    AWS_ACCESS_KEY_ID: Optional[str] = Field(None, description="AWS access key ID")
    AWS_SECRET_ACCESS_KEY: Optional[SecretStr] = Field(None, description="AWS secret access key")
    AWS_REGION: str = Field("us-east-1", description="AWS region for Bedrock")
    BEDROCK_MODEL_ID: str = Field("anthropic.claude-3-sonnet-20240229-v1:0", description="Bedrock model ID")
    
    # --- NVIDIA NIM Settings ---
    NVIDIA_API_KEY: Optional[SecretStr] = Field(None, description="NVIDIA API Key for SQL generation")
    NVIDIA_NIM_KEY: Optional[SecretStr] = Field(None, description="NVIDIA NIM Key (Alias for API Key)")
    NVIDIA_NIM_URL: str = Field(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        description="NVIDIA NIM API URL"
    )

    # --- Project Metadata ---
    PROJECT_ID: str = Field("accuron-be", description="Project ID for metadata")
    
    # --- Encryption Settings ---
    ENCRYPTION_KEY: Optional[SecretStr] = Field(
        None,
        description="AES-256-GCM encryption key for encrypting sensitive data in API responses (base64-encoded, 32 bytes)"
    )

    @field_validator("ENCRYPTION_KEY", mode="after")
    @classmethod
    def validate_encryption_key(cls, v: Optional[SecretStr]) -> Optional[SecretStr]:
        """Validate that the encryption key is a valid base64-encoded 32-byte key."""
        if v is None:
            return None
        
        import base64
        try:
            decoded = base64.b64decode(v.get_secret_value())
            if len(decoded) != 32:
                raise ValueError(f"ENCRYPTION_KEY must be 32 bytes after decoding (got {len(decoded)} bytes)")
        except Exception as e:
            if isinstance(e, ValueError):
                raise e
            raise ValueError(f"ENCRYPTION_KEY must be a valid base64-encoded string: {e}")
        return v
    SECURE_HSTS_SECONDS: int = Field(
        31536000,  # 1 year
        description="Strict-Transport-Security max-age in seconds",
        ge=0,
    )
    SECURE_HSTS_INCLUDE_SUBDOMAINS: bool = Field(
        True, description="Include subdomains in HSTS"
    )
    SECURE_HSTS_PRELOAD: bool = Field(True, description="Enable HSTS preload")
    ALLOWED_HOSTS: List[str] = Field(
        ["*.acuron.ai", "acuron.ai", "devadmin.acuron.ai", "devweb.acuron.ai", "localhost", "127.0.0.1"],
        description="Allowed hostnames for the application",
    )
    CORS_ORIGINS: List[str] = Field(
        [
            "http://localhost:3000", 
            "https://devadmin.acuron.ai", 
            "https://devweb.acuron.ai",
            "https://acuron.ai",
            "https://dev.d20ljcqowuku0s.amplifyapp.com"
        ],
        description="Allowed CORS origins",
    )

    # --- Database Settings ---
    DATABASE_URL_ENV: Optional[str] = Field(None, alias="DATABASE_URL", description="Override Database URL")
    POSTGRES_HOST: str = Field("localhost", description="PostgreSQL host")
    POSTGRES_PORT: int = Field(5432, description="PostgreSQL port", gt=0, lt=65536)
    POSTGRES_DB: str = Field("acuron_db", description="PostgreSQL database name")
    POSTGRES_USER: str = Field("postgres", description="PostgreSQL username")
    POSTGRES_PASSWORD: SecretStr = Field(..., description="PostgreSQL password")

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        """Construct the database URL from components or use override."""
        if self.DATABASE_URL_ENV:
            return self.DATABASE_URL_ENV
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:"
            f"{self.POSTGRES_PASSWORD.get_secret_value()}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    SQLALCHEMY_ECHO: bool = Field(False, description="Enable SQLAlchemy echo")

    # --- Logging Settings ---
    LOG_LEVEL: str = Field(
        "INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
        pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$",
    )
    LOG_DIR: Optional[Path] = Field(
        None, description="Directory to store log files (if None, logs only to console)"
    )
    LOG_MAX_SIZE_MB: int = Field(
        100, description="Maximum size of log files before rotation (in MB)", gt=0
    )
    LOG_RETENTION_DAYS: int = Field(
        30, description="Number of days to keep log files before deletion", gt=0
    )
    LOGGING_INCLUDE_PAYLOAD: bool = Field(
        False,
        description="Include request/response payloads in logs (caution: may contain sensitive data)",
    )

    # --- Advanced Cache Configuration ---
    ADVANCED_CACHE_ENABLED: bool = Field(
        False, description="Enable advanced cache configuration"
    )
    ADVANCED_CACHE_TTL: int = Field(
        60, description="Advanced cache TTL in seconds", gt=0
    )

    # --- JWT Settings ---
    JWT_ALGORITHM: str = Field(
        "RS256",
        description="JWT signing algorithm",
        pattern="^(RS256|RS384|RS512|HS256|HS384|HS512|ES256|ES384|ES512)$",
    )
    JWT_ALLOWED_ALGORITHMS: List[str] = Field(
        default_factory=lambda: ["RS256", "RS384", "RS512", "HS256", "HS384", "HS512"],
        description="Allowed JWT algorithms for token validation",
    )
    JWT_PRIVATE_KEY: Optional[str] = Field(
        None,
        description="JWT private key content (alternative to JWT_PRIVATE_KEY_PATH)",
    )
    JWT_PUBLIC_KEY: Optional[str] = Field(
        None, description="JWT public key content (alternative to JWT_PUBLIC_KEY_PATH)"
    )
    
    # Calculate project root (3 levels up from this file: app/core/config.py -> app/core -> app -> root)
    # This ensures we always look for keys in the project root, regardless of where the app is run from
    PROJECT_ROOT: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parent.parent.parent,
        description="Root directory of the project"
    )

    JWT_PRIVATE_KEY_PATH: Optional[Path] = Field(
        Path("keys/jwt_private_key.pem"),
        description="Path to JWT private key file (PEM format)",
    )
    JWT_PUBLIC_KEY_PATH: Optional[Path] = Field(
        Path("keys/jwt_public_key.pem"),
        description="Path to JWT public key file (PEM format)",
    )

    @field_validator("JWT_PRIVATE_KEY_PATH", "JWT_PUBLIC_KEY_PATH", mode="after")
    @classmethod
    def resolve_key_path(cls, v: Optional[Path], info: Any) -> Optional[Path]:
        """Resolve key path relative to project root if it's not absolute."""
        if v is None:
            return None
        
        # If path is absolute, return it as is
        if v.is_absolute():
            return v
            
        # Get project root from the instance if available, or calculate it
        # Note: We can't easily access other fields in a validator without the instance,
        # but we can recalculate the root the same way
        project_root = Path(__file__).resolve().parent.parent.parent
        return project_root / v
    JWT_KID: Optional[str] = Field(
        "acuron-jwt-key-1",
        description="Key ID for JWT header. Defaults to 'acuron-jwt-key-1' if not provided.",
        min_length=1,
    )
    JWT_ISSUER: str = Field(
        "https://acuron.ai/auth", description="JWT issuer claim", min_length=1
    )
    JWT_AUDIENCE: str = Field(
        "acuron-application", description="JWT audience claim", min_length=1
    )
    JWT_ACCESS_TOKEN_EXPIRE_SECONDS: int = Field(
        900, description="Access token expiration time in seconds", gt=0  # 15 minutes
    )
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        7, description="Refresh token expiration time in days", gt=0
    )
    JWT_LEEWAY_SECONDS: int = Field(
        30, description="Clock skew leeway in seconds", ge=0
    )
    JWT_SECRET_KEY: Optional[SecretStr] = Field(
        None, description="Fallback secret key for HS* algorithms"
    )

    # --- Cookie Settings ---
    COOKIE_ACCESS_TOKEN_NAME: str = Field(
        "access_token", description="Name of the access token cookie", min_length=1
    )
    COOKIE_REFRESH_TOKEN_NAME: str = Field(
        "refresh_token", description="Name of the refresh token cookie", min_length=1
    )
    COOKIE_DOMAIN: Optional[str] = Field(None, description="Domain for the cookies")
    COOKIE_SECURE: bool = Field(
        True, description="Set Secure flag on cookies (HTTPS only)"
    )
    COOKIE_HTTPONLY: bool = Field(True, description="Set HttpOnly flag on cookies")
    COOKIE_SAMESITE: str = Field(
        "strict",
        description="SameSite attribute for cookies",
        pattern="^(strict|lax|none)$",
    )
    COOKIE_MAX_AGE_REFRESH: int = Field(
        604800,  # 7 days
        description="Maximum age for refresh token cookie in seconds",
        gt=0,
    )
    COOKIE_MAX_AGE_ACCESS: int = Field(
        900,  # 15 minutes
        description="Maximum age for access token cookie in seconds",
        gt=0,
    )

    # --- CSRF Protection ---
    ENABLE_CSRF_PROTECTION: bool = Field(True, description="Enable CSRF protection")
    CSRF_COOKIE_NAME: str = Field(
        "csrf_token", description="Name of the CSRF token cookie", min_length=1
    )
    CSRF_HEADER_NAME: str = Field(
        "X-CSRF-Token", description="Name of the CSRF token header", min_length=1
    )

    # --- Authentication ---
    ENABLE_HYBRID_AUTH: bool = Field(
        True, description="Enable hybrid authentication (JWT + Session)"
    )
    ALLOW_SUPERADMIN_CREATION: bool = Field(
        False, description="Allow superadmin creation through API"
    )
    SUPERADMIN_EMAIL: EmailStr = Field(
        "admin@acuron.ai", description="Superadmin email address"
    )
    SUPERADMIN_USERNAME: str = Field(
        "admin", description="Superadmin username", min_length=3, max_length=50
    )
    SUPERADMIN_PASSWORD: SecretStr = Field(
        "ChangeMe123!",
        description="Superadmin password (change in production)",
        min_length=12,
    )

    # --- Email Configuration ---
    EMAIL_SERVICE_PROVIDER: Literal["ses", "smtp", "mock"] = Field(
        "ses", description="Email service provider"
    )
    EMAIL_ENABLED: bool = Field(True, description="Enable email sending")
    EMAIL_SUPPRESS_IN_DEVELOPMENT: bool = Field(
        True, description="Suppress sending emails in development"
    )
    EMAIL_RESET_TOKEN_EXPIRE_MINUTES: int = Field(
        30, description="Expiration time for email reset tokens in minutes", gt=0
    )
    EMAIL_BRAND_NAME: str = Field(
        "Acuron", description="Brand name for email templates"
    )
    EMAIL_SUPPORT_EMAIL: EmailStr = Field(
        "support@acuron.ai", description="Support email address"
    )
    EMAIL_WEBSITE_URL: str = Field(
        "https://acuron.ai", description="Website URL for email templates"
    )
    EMAIL_LOGO_URL: Optional[str] = Field(
        None,
        description="URL to the logo for email templates. Should be a valid URL or None.",
        pattern=r"^(https?://[^\s/$.?#][^\s]*)?$",
    )
    ALLOWED_EMAIL_DOMAINS: Union[List[str], str] = Field(
        default_factory=list,
        description="List of allowed email domains (empty list allows all domains). "
        "Example: ['acuron.ai', 'example.com'] or 'acuron.ai,example.com'",
    )

    # --- AWS Configuration ---
    # Note: If not provided, boto3 will use IAM roles or default credential chain
    AWS_ACCESS_KEY_ID: Optional[str] = Field(
        None, description="AWS access key ID (optional - will use IAM role if not provided)"
    )
    AWS_SECRET_ACCESS_KEY: Optional[SecretStr] = Field(
        None, description="AWS secret access key (optional - will use IAM role if not provided)"
    )
    AWS_SES_REGION: str = Field("us-east-1", description="AWS SES region")
    AWS_SES_FROM_EMAIL: EmailStr = Field(
        "no-reply@acuron.ai", description="Default from email address for SES"
    )
    AWS_SES_FROM_NAME: str = Field("Acuron", description="Default from name for SES")
    AWS_SES_CONFIGURATION_SET: Optional[str] = Field(
        None, description="AWS SES configuration set"
    )

    # --- AWS S3 Configuration ---
    AWS_S3_BUCKET_NAME: str = Field(
        "acuron-upload-backend", description="AWS S3 bucket name for file uploads"
    )
    AWS_S3_REGION: str = Field(
        "us-east-1", description="AWS S3 region"
    )
    AWS_S3_PROFILE_PHOTO_PREFIX: str = Field(
        "profile-photos", description="S3 prefix/folder for profile photos"
    )

    # --- SMTP Configuration ---
    SMTP_HOST: Optional[str] = Field(None, description="SMTP server host")
    SMTP_PORT: int = Field(587, description="SMTP server port", gt=0, lt=65536)
    SMTP_USER: Optional[str] = Field(None, description="SMTP username")
    SMTP_PASSWORD: Optional[SecretStr] = Field(None, description="SMTP password")
    SMTP_USE_TLS: bool = Field(True, description="Use TLS for SMTP")

    # --- Email Rate Limiting ---
    EMAIL_RATE_LIMIT_PER_MINUTE: int = Field(
        60, description="Maximum emails per minute", ge=1
    )
    EMAIL_RATE_LIMIT_PER_HOUR: int = Field(
        1000, description="Maximum emails per hour", ge=1
    )
    EMAIL_RATE_LIMIT_PER_DAY: int = Field(
        10000, description="Maximum emails per day", ge=1
    )

    # --- Timezone & Report Email Schedule (CST) ---
    REPORT_TIMEZONE: str = Field(
        "America/Chicago",
        description="Timezone for report scheduling and display (CST = America/Chicago)",
    )
    CUSTOM_REPORT_EMAIL_SCHEDULE_TIME: str = Field(
        "11:00",
        description="Time of day (HH:MM, 24h) in REPORT_TIMEZONE when scheduled custom report emails are sent (e.g. 11:00 = 11:00 AM morning)",
    )

    # --- Redis Configuration ---
    REDIS_HOST: str = Field("localhost", description="Redis server host")
    REDIS_PORT: int = Field(6379, description="Redis server port", gt=0, lt=65536)
    REDIS_DB: int = Field(0, description="Redis database number", ge=0)
    REDIS_PASSWORD: Optional[SecretStr] = Field(None, description="Redis password")
    REDIS_MAX_MEMORY: str = Field(
        "256mb", description="Maximum memory for Redis", pattern=r"^\d+(kb|mb|gb|tb)?$"
    )
    REDIS_MAXMEMORY_POLICY: str = Field(
        "allkeys-lru",
        description="Redis maxmemory policy",
        pattern="^(noeviction|allkeys-lru|volatile-lru|allkeys-random|volatile-random|volatile-ttl|volatile-lfu|allkeys-lfu)$",
    )

    @computed_field
    @property
    def REDIS_URL(self) -> str:
        """Construct the Redis URL from components."""
        password = (
            f":{self.REDIS_PASSWORD.get_secret_value()}@" if self.REDIS_PASSWORD else ""
        )
        return f"redis://{password}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # --- Cache Configuration ---
    CACHE_DEFAULT_TTL_MINUTES: int = Field(
        15, description="Default cache TTL in minutes", ge=1
    )
    CACHE_DASHBOARD_TTL_HOURS: int = Field(
        1, description="Dashboard cache TTL in hours", ge=1
    )
    CACHE_SESSION_TTL_HOURS: int = Field(
        24, description="Session cache TTL in hours", ge=1
    )
    CACHE_QUERY_TTL_MINUTES: int = Field(
        15, description="Query cache TTL in minutes", ge=1
    )
    CACHE_ENABLED: bool = Field(True, description="Enable caching")
    CACHE_SERIALIZER: Literal["json", "pickle"] = Field(
        "json", description="Cache serializer"
    )

    # --- Qdrant Configuration ---
    QDRANT_HTTP_PORT: int = Field(
        6333, description="Qdrant HTTP API port", gt=0, lt=65536
    )
    QDRANT_GRPC_PORT: int = Field(
        6334, description="Qdrant gRPC API port", gt=0, lt=65536
    )
    QDRANT_API_KEY: Optional[SecretStr] = Field(None, description="Qdrant API key")
    QDRANT_URL: str = Field("http://localhost:6333", description="Qdrant HTTP API URL")
    QDRANT_GRPC_URL: str = Field(
        "grpc://localhost:6334", description="Qdrant gRPC API URL"
    )
    QDRANT_COLLECTION: str = Field(
        "acuron_vectors", description="Default Qdrant collection name"
    )

    # --- Frontend Configuration ---
    FRONTEND_URL: str = Field(
        "https://devadmin.acuron.ai", 
        description="Admin panel frontend URL for password reset and admin-related links"
    )
    ORG_FRONTEND_URL: Optional[str] = Field(
        None,
        description="Organization users' frontend URL for invitations and password reset. "
        "If not set, falls back to FRONTEND_URL for backward compatibility."
    )

    @computed_field
    @property
    def EFFECTIVE_ORG_FRONTEND_URL(self) -> str:
        """Get the effective organization frontend URL with fallback."""
        return self.ORG_FRONTEND_URL or self.FRONTEND_URL

    # --- Audit Logging ---
    AUDIT_LOG_RETENTION_DAYS: int = Field(
        365, description="Number of days to retain audit logs", ge=1
    )
    AUDIT_LOG_BATCH_SIZE: int = Field(
        1000, description="Number of records to process in each batch", ge=1
    )
    ALERT_EMAIL: EmailStr = Field(
        "alerts@acuron.ai", description="Email address for alerts"
    )

    # --- SSL/TLS Configuration ---
    SSL_CERT: Optional[Path] = Field(None, description="Path to SSL certificate file")
    SSL_KEY: Optional[Path] = Field(None, description="Path to SSL private key file")

    # --- Rate Limiting ---
    RATE_LIMITING_ENABLED: bool = Field(False, description="Enable rate limiting")
    RATE_LIMITING_WINDOW: int = Field(
        60, description="Rate limiting window in seconds", gt=0
    )
    RATE_LIMITING_MAX_REQUESTS: int = Field(
        100, description="Maximum number of requests per window", gt=0
    )
    RATE_LIMIT: str = Field(
        "100/minute",
        description="Global rate limit (requests per minute)",
        pattern=r"^\d+/(second|minute|hour|day)$",
    )
    RATE_LIMIT_WINDOW: int = Field(60, description="Rate limit window in seconds", ge=1)
    AUTH_RATE_LIMIT: str = Field(
        "5/minute",
        description="Authentication endpoint rate limit",
        pattern=r"^\d+/(second|minute|hour|day)$",
    )
    API_RATE_LIMIT: str = Field(
        "60/minute",
        description="Regular API endpoint rate limit",
        pattern=r"^\d+/(second|minute|hour|day)$",
    )
    ADMIN_RATE_LIMIT: str = Field(
        "200/minute",
        description="Admin endpoint rate limit",
        pattern=r"^\d+/(second|minute|hour|day)$",
    )
    RATE_LIMIT_ENABLED: bool = Field(True, description="Enable rate limiting")
    RATE_LIMIT_HEADER: str = Field("X-RateLimit", description="Rate limit header name")

    # --- Distributed Tracing & OpenTelemetry Configuration ---
    # Service Identification
    OTEL_SERVICE_NAME: str = Field(
        "acuron-be",
        description="Service name used for distributed tracing and OpenTelemetry resource attributes",
    )
    OTEL_SERVICE_VERSION: str = Field(
        "1.0.0",
        description="Service version used for distributed tracing and OpenTelemetry resource attributes",
    )

    # OTLP Exporter Configuration
    OTEL_EXPORTER_OTLP_ENDPOINT: str = Field(
        "http://localhost:4317",
        description="OTLP collector endpoint for exporting traces, metrics, and logs",
        pattern=r"^https?://[\w.-]+(:\d+)?(/.*)?$",
    )
    OTEL_EXPORTER_OTLP_INSECURE: bool = Field(
        True, description="Use insecure connection for OTLP exporter (development only)"
    )
    OTEL_EXPORTER_JAEGER_ENDPOINT: Optional[str] = Field(
        None, description="Direct Jaeger exporter endpoint (if not using OTLP)"
    )

    # --- Tracing Configuration ---
    TRACING_ENABLED: bool = Field(
        True, description="Enable/disable distributed tracing functionality"
    )
    TRACING_EXPORTER_TYPE: Literal["jaeger", "otlp", "console"] = Field(
        "console",
        description="Tracing exporter type. Options: 'jaeger', 'otlp', or 'console' for development",
    )

    # Jaeger Exporter Configuration
    TRACING_JAEGER_ENDPOINT: Optional[str] = Field(
        "http://localhost:14268/api/traces",
        description="Jaeger collector endpoint (used when TRACING_EXPORTER_TYPE=jaeger)",
    )

    # OTLP Exporter Configuration (for tracing service)
    TRACING_OTLP_ENDPOINT: str = Field(
        "http://localhost:4317",
        description="OTLP collector endpoint (used when TRACING_EXPORTER_TYPE=otlp)",
        pattern=r"^https?://[\w.-]+(:\d+)?(/.*)?$",
    )
    TRACING_OTLP_HEADERS: Optional[Dict[str, str]] = Field(
        None,
        description="Additional headers to include in OTLP export requests (e.g., {'Authorization': 'Bearer token'})",
    )

    # Sampling and Batching
    TRACING_SAMPLE_RATE: float = Field(
        1.0,
        description="Trace sampling rate (0.0 to 1.0). 1.0 means sample all traces, 0.5 means sample 50% of traces",
        ge=0.0,
        le=1.0,
    )
    TRACING_BATCH_SIZE: int = Field(
        512, description="Maximum number of spans to batch before export", ge=1, le=2048
    )
    TRACING_MAX_EXPORT_BATCH_SIZE: int = Field(
        512,
        description="Maximum number of spans to export in a single batch",
        ge=1,
        le=2048,
    )
    TRACING_EXPORT_TIMEOUT_MILLIS: int = Field(
        30000,
        description="Maximum time in milliseconds to wait before exporting a batch",
        ge=1000,
        le=60000,
    )

    # Data Collection Settings
    TRACING_INCLUDE_PAYLOADS: bool = Field(
        False,
        description="Include request/response payloads in traces (WARNING: may contain sensitive data)",
    )
    TRACING_INCLUDE_HEADERS: bool = Field(
        False,
        description="Include HTTP headers in traces (WARNING: may contain sensitive data)",
    )

    APP_PORT: int = Field(8000, description="Application port", gt=0, lt=65536)

    # --- Observability Configuration ---
    # Ports
    JAEGER_UI_PORT: int = Field(16686, description="Jaeger UI port", gt=0, lt=65536)

    # Batch Processing
    OTEL_BATCH_TIMEOUT: str = Field("1s", description="Timeout for batch processing")
    OTEL_BATCH_SIZE: int = Field(
        1024, description="Default batch size for telemetry data"
    )
    OTEL_BATCH_MAX_SIZE: int = Field(
        2048, description="Maximum batch size for telemetry data"
    )

    # Memory Management
    OTEL_MEMORY_CHECK_INTERVAL: str = Field(
        "1s", description="Interval for memory usage checks"
    )
    OTEL_MEMORY_LIMIT_MIB: int = Field(
        512, description="Memory limit in MiB for the collector"
    )
    OTEL_MEMORY_SPIKE_LIMIT_MIB: int = Field(
        128, description="Spike limit in MiB for memory usage"
    )

    # Resource Detection
    OTEL_RESOURCE_DETECTORS: str = Field(
        "[env,system]", description="List of resource detectors to use"
    )
    OTEL_RESOURCE_DETECTION_TIMEOUT: str = Field(
        "5s", description="Timeout for resource detection"
    )
    OTEL_RESOURCE_OVERRIDE: bool = Field(
        False, description="Whether to override existing resource attributes"
    )

    # Telemetry
    OTEL_TELEMETRY_LOGS_LEVEL: str = Field(
        "info", description="Log level for collector telemetry"
    )
    OTEL_TELEMETRY_METRICS_LEVEL: str = Field(
        "basic", description="Metrics level for collector telemetry"
    )
    OTEL_TELEMETRY_METRICS_ADDRESS: str = Field(
        "0.0.0.0:8888", description="Address for collector telemetry metrics"
    )

    # --- Advanced Cache Configuration ---
    CACHE_L1_SIZE: int = Field(1000, description="L1 (in-memory) cache size", ge=1)
    CACHE_L1_TTL_SECONDS: int = Field(300, description="L1 cache TTL in seconds", ge=1)
    CACHE_L2_ENABLED: bool = Field(True, description="Enable L2 (Redis) cache")
    CACHE_WRITE_BEHIND: bool = Field(False, description="Enable write-behind caching")
    CACHE_WRITE_BEHIND_BATCH_SIZE: int = Field(
        100, description="Write-behind batch size", ge=1
    )
    CACHE_INVALIDATION_STRATEGY: Literal["ttl", "manual", "event"] = Field(
        "ttl", description="Cache invalidation strategy"
    )
    CACHE_COMPRESSION_ENABLED: bool = Field(
        False, description="Enable cache compression"
    )
    CACHE_ENCRYPTION_ENABLED: bool = Field(False, description="Enable cache encryption")

    # --- Event Publisher Configuration ---
    EVENT_PUBLISHER_ENABLED: bool = Field(True, description="Enable event publisher")
    EVENT_PUBLISHER_CONCURRENT: bool = Field(
        True, description="Enable concurrent event handlers"
    )
    EVENT_PUBLISHER_MAX_CONCURRENT: int = Field(
        10, description="Max concurrent event handlers", ge=1
    )
    EVENT_AUDIT_ENABLED: bool = Field(True, description="Enable audit event handler")
    EVENT_NOTIFICATION_ENABLED: bool = Field(
        True, description="Enable notification event handler"
    )
    EVENT_NOTIFICATION_MIN_SEVERITY: str = Field(
        "warning",
        description="Minimum severity for notifications",
        pattern=r"^(debug|info|warning|error|critical)$",
    )
    EVENT_METRICS_ENABLED: bool = Field(
        True, description="Enable metrics event handler"
    )
    EVENT_METRICS_RETENTION_HOURS: int = Field(
        24, description="Metrics retention in hours", ge=1
    )
    EVENT_METRICS_MAX_EVENTS: int = Field(
        10000, description="Max metrics events in memory", ge=1
    )
    EVENT_DEFAULT_MAX_RETRIES: int = Field(
        3, description="Default max retries for events", ge=0
    )
    EVENT_DEFAULT_RETRY_DELAY: int = Field(
        60, description="Default retry delay in seconds", ge=0
    )
    EVENT_WEBHOOKS: Optional[str] = Field(
        None, description="JSON string configuration for webhooks"
    )

    # --- Validation Methods ---
    @field_validator("ALLOWED_EMAIL_DOMAINS", mode="before")
    @classmethod
    def parse_allowed_email_domains(cls, v: Any) -> Any:
        """Parse comma-separated string into list."""
        if isinstance(v, str):
            if v.strip() == "":
                return []
            return [d.strip() for d in v.split(",") if d.strip()]
        return v

    @model_validator(mode="after")
    def expand_env_vars(self) -> "Settings":
        """Expand environment variable placeholders in URLs."""
        settings_dict = self.model_dump()

        def expand_vars(text: str) -> str:
            """Expand ${VAR} or $VAR placeholders using settings."""

            def replacer(match):
                var_name = match.group(1) or match.group(2)
                value = settings_dict.get(
                    var_name, os.environ.get(var_name, match.group(0))
                )
                return str(value) if value is not None else match.group(0)

            pattern = r"\$\{([^}]+)\}|\$([A-Za-z_][A-Za-z0-9_]*)"
            return re.sub(pattern, replacer, text)

        # Expand variables in URL fields
        url_fields = [
            "FRONTEND_URL",
            "EMAIL_WEBSITE_URL",
            "EMAIL_LOGO_URL",  # Only include non-property fields
        ]

        # Get a set of property names to skip
        property_fields = {
            name
            for name, value in vars(type(self)).items()
            if isinstance(value, property)
        }

        for field in url_fields:
            if hasattr(self, field) and field not in property_fields:
                value = getattr(self, field)
                if value and isinstance(value, str):
                    expanded = expand_vars(str(value))
                    setattr(self, field, expanded)

        return self

    @model_validator(mode="after")
    def validate_jwt_keys(self) -> "Settings":
        """Validate and load JWT keys if needed."""
        from app.core.security.key_loader import KeyLoader

        if not (self.JWT_PRIVATE_KEY and self.JWT_PUBLIC_KEY):
            try:
                keys = KeyLoader(settings=self).load_keys()
                if keys.get("JWT_PRIVATE_KEY"):
                    self.JWT_PRIVATE_KEY = keys["JWT_PRIVATE_KEY"]
                if keys.get("JWT_PUBLIC_KEY"):
                    self.JWT_PUBLIC_KEY = keys["JWT_PUBLIC_KEY"]
            except Exception as e:
                if self.ENV == "production":
                    raise ValueError(f"Failed to load JWT keys: {e}") from e
                # In development, we can continue without keys for better DX
        return self

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Validate settings specific to production environment."""
        if self.ENV == "production":
            if self.DEBUG:
                raise ValueError("DEBUG must be False in production")
            if not self.COOKIE_SECURE:
                raise ValueError("COOKIE_SECURE must be True in production")
            if self.SUPERADMIN_PASSWORD.get_secret_value() == "ChangeMe123!":
                raise ValueError("SUPERADMIN_PASSWORD must be changed in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings.

    This function is cached to prevent reloading environment variables on every call.
    """
    return Settings()
