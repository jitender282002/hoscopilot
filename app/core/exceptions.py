from typing import Any, Optional, Dict

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base application exception with structured error support.

    This serves as the base class for all custom exceptions in the application.
    It extends FastAPI's HTTPException to provide consistent error responses.
    """

    def __init__(
        self,
        status_code: int,
        detail: str = "",
        code: Optional[str] = None,
        meta: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        """Initialize the exception.

        Args:
            status_code: HTTP status code
            detail: Human-readable error message
            code: Machine-readable error code (defaults to status code name)
            meta: Additional error metadata
            headers: Optional HTTP headers
        """
        # Store structured data
        self.code = code or self.__class__.__name__.upper()
        self.meta = meta or {}

        # Determine main message
        message = detail or self.__class__.__doc__ or "An error occurred"

        super().__init__(
            status_code=status_code,
            detail=message,
            headers=headers or {},
        )


# ========================================================================
# 4xx Client Errors
# ========================================================================


class BadRequestException(AppException):
    """400 Bad Request - The server cannot process the request due to client error."""

    def __init__(
        self,
        detail: str = "Bad Request",
        code: str = "BAD_REQUEST",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            code=code,
            meta=meta,
        )


class UnauthorizedException(AppException):
    """401 Unauthorized - Authentication is required and has failed or has not been provided."""

    def __init__(
        self,
        detail: str = "Unauthorized",
        code: str = "UNAUTHORIZED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            code=code,
            meta=meta,
            headers={"WWW-Authenticate": "Bearer"},
        )


class TokenError(UnauthorizedException):
    """Base error for token issues."""

    def __init__(
        self,
        detail: str = "Invalid token",
        code: str = "TOKEN_ERROR",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(detail=detail, code=code, meta=meta)


class InvalidTokenError(TokenError):
    """Error raised when token is invalid."""

    def __init__(
        self,
        detail: str = "Token is invalid",
        code: str = "TOKEN_INVALID",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(detail=detail, code=code, meta=meta)


class TokenExpiredError(TokenError):
    """Error raised when token has expired."""

    def __init__(
        self,
        detail: str = "Token has expired",
        code: str = "TOKEN_EXPIRED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(detail=detail, code=code, meta=meta)


class TokenRevokedError(TokenError):
    """Error raised when token has been revoked."""

    def __init__(
        self,
        detail: str = "Token has been revoked",
        code: str = "TOKEN_REVOKED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(detail=detail, code=code, meta=meta)


class PaymentRequiredException(AppException):
    """402 Payment Required - Reserved for future use."""

    def __init__(
        self,
        detail: str = "Payment Required",
        code: str = "PAYMENT_REQUIRED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=detail,
            code=code,
            meta=meta,
        )


class ForbiddenException(AppException):
    """403 Forbidden - The request was valid, but the server is refusing action."""

    def __init__(
        self,
        detail: str = "Forbidden",
        code: str = "FORBIDDEN",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            code=code,
            meta=meta,
        )


class NotFoundException(AppException):
    """404 Not Found - The requested resource could not be found."""

    def __init__(
        self,
        detail: str = "Resource not found",
        code: str = "NOT_FOUND",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
            code=code,
            meta=meta,
        )


class MethodNotAllowedException(AppException):
    """405 Method Not Allowed - A request method is not supported for the requested resource."""

    def __init__(
        self,
        detail: str = "Method not allowed",
        code: str = "METHOD_NOT_ALLOWED",
        meta: Optional[Dict[str, Any]] = None,
        allowed_methods: Optional[list[str]] = None,
    ) -> None:
        headers = {"Allow": ", ".join(allowed_methods)} if allowed_methods else None
        super().__init__(
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
            detail=detail,
            code=code,
            meta=meta,
            headers=headers,
        )


class NotAcceptableException(AppException):
    """406 Not Acceptable - The requested resource is capable of generating only content not acceptable."""

    def __init__(
        self,
        detail: str = "Not Acceptable",
        code: str = "NOT_ACCEPTABLE",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_406_NOT_ACCEPTABLE,
            detail=detail,
            code=code,
            meta=meta,
        )


class ProxyAuthenticationRequiredException(AppException):
    """407 Proxy Authentication Required - The client must first authenticate itself with the proxy."""

    def __init__(
        self,
        detail: str = "Proxy Authentication Required",
        code: str = "PROXY_AUTHENTICATION_REQUIRED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_407_PROXY_AUTHENTICATION_REQUIRED,
            detail=detail,
            code=code,
            meta=meta,
            headers={"Proxy-Authenticate": "Basic"},
        )


class RequestTimeoutException(AppException):
    """408 Request Timeout - The server timed out waiting for the request."""

    def __init__(
        self,
        detail: str = "Request Timeout",
        code: str = "REQUEST_TIMEOUT",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_408_REQUEST_TIMEOUT,
            detail=detail,
            code=code,
            meta=meta,
        )


class ConflictException(AppException):
    """409 Conflict - The request conflicts with the current state of the server."""

    def __init__(
        self,
        detail: str = "Conflict",
        code: str = "CONFLICT",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail,
            code=code,
            meta=meta,
        )


class GoneException(AppException):
    """410 Gone - The resource requested is no longer available."""

    def __init__(
        self,
        detail: str = "Gone",
        code: str = "GONE",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_410_GONE,
            detail=detail,
            code=code,
            meta=meta,
        )


class LengthRequiredException(AppException):
    """411 Length Required - The request did not specify the length of its content."""

    def __init__(
        self,
        detail: str = "Length Required",
        code: str = "LENGTH_REQUIRED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_411_LENGTH_REQUIRED,
            detail=detail,
            code=code,
            meta=meta,
        )


class PreconditionFailedException(AppException):
    """412 Precondition Failed - The server does not meet one of the preconditions."""

    def __init__(
        self,
        detail: str = "Precondition Failed",
        code: str = "PRECONDITION_FAILED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail=detail,
            code=code,
            meta=meta,
        )


class PayloadTooLargeException(AppException):
    """413 Payload Too Large - The request is larger than the server is willing or able to process."""

    def __init__(
        self,
        detail: str = "Payload Too Large",
        code: str = "PAYLOAD_TOO_LARGE",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=detail,
            code=code,
            meta=meta,
        )


class UriTooLongException(AppException):
    """414 URI Too Long - The URI provided was too long for the server to process."""

    def __init__(
        self,
        detail: str = "URI Too Long",
        code: str = "URI_TOO_LONG",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_414_REQUEST_URI_TOO_LONG,
            detail=detail,
            code=code,
            meta=meta,
        )


class UnsupportedMediaTypeException(AppException):
    """415 Unsupported Media Type - The request entity has a media type which the server or resource does not support."""

    def __init__(
        self,
        detail: str = "Unsupported Media Type",
        code: str = "UNSUPPORTED_MEDIA_TYPE",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=detail,
            code=code,
            meta=meta,
        )


class RangeNotSatisfiableException(AppException):
    """416 Range Not Satisfiable - The client has asked for a portion of the file but the server cannot supply that portion."""

    def __init__(
        self,
        detail: str = "Range Not Satisfiable",
        code: str = "RANGE_NOT_SATISFIABLE",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail=detail,
            code=code,
            meta=meta,
        )


class ExpectationFailedException(AppException):
    """417 Expectation Failed - The server cannot meet the requirements of the Expect request-header field."""

    def __init__(
        self,
        detail: str = "Expectation Failed",
        code: str = "EXPECTATION_FAILED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_417_EXPECTATION_FAILED,
            detail=detail,
            code=code,
            meta=meta,
        )


class TeapotException(AppException):
    """418 I'm a teapot - This code was defined as an April Fools' joke in 1998."""

    def __init__(
        self,
        detail: str = "I'm a teapot",
        code: str = "TEAPOT",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_418_IM_A_TEAPOT,
            detail=detail,
            code=code,
            meta=meta,
        )


class MisdirectedRequestException(AppException):
    """421 Misdirected Request - The request was directed at a server that is not able to produce a response."""

    def __init__(
        self,
        detail: str = "Misdirected Request",
        code: str = "MISDIRECTED_REQUEST",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_421_MISDIRECTED_REQUEST,
            detail=detail,
            code=code,
            meta=meta,
        )


class UnprocessableEntityException(AppException):
    """422 Unprocessable Entity - The request was well-formed but was unable to be followed due to semantic errors."""

    def __init__(
        self,
        detail: str = "Unprocessable Entity",
        code: str = "UNPROCESSABLE_ENTITY",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detail,
            code=code,
            meta=meta,
        )


class LockedException(AppException):
    """423 Locked - The resource that is being accessed is locked."""

    def __init__(
        self,
        detail: str = "Locked",
        code: str = "LOCKED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_423_LOCKED,
            detail=detail,
            code=code,
            meta=meta,
        )


class FailedDependencyException(AppException):
    """424 Failed Dependency - The request failed because it depended on another request and that request failed."""

    def __init__(
        self,
        detail: str = "Failed Dependency",
        code: str = "FAILED_DEPENDENCY",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_424_FAILED_DEPENDENCY,
            detail=detail,
            code=code,
            meta=meta,
        )


class TooEarlyException(AppException):
    """425 Too Early - Indicates that the server is unwilling to risk processing a request that might be replayed."""

    def __init__(
        self,
        detail: str = "Too Early",
        code: str = "TOO_EARLY",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_425_TOO_EARLY,
            detail=detail,
            code=code,
            meta=meta,
        )


class UpgradeRequiredException(AppException):
    """426 Upgrade Required - The client should switch to a different protocol."""

    def __init__(
        self,
        detail: str = "Upgrade Required",
        code: str = "UPGRADE_REQUIRED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_426_UPGRADE_REQUIRED,
            detail=detail,
            code=code,
            meta=meta,
        )


class PreconditionRequiredException(AppException):
    """428 Precondition Required - The origin server requires the request to be conditional."""

    def __init__(
        self,
        detail: str = "Precondition Required",
        code: str = "PRECONDITION_REQUIRED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_428_PRECONDITION_REQUIRED,
            detail=detail,
            code=code,
            meta=meta,
        )


class TooManyRequestsException(AppException):
    """429 Too Many Requests - The user has sent too many requests in a given amount of time."""

    def __init__(
        self,
        detail: str = "Too Many Requests",
        code: str = "TOO_MANY_REQUESTS",
        meta: Optional[Dict[str, Any]] = None,
        retry_after: Optional[int] = None,
    ) -> None:
        headers = {"Retry-After": str(retry_after)} if retry_after else None
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=detail,
            code=code,
            meta=meta,
            headers=headers,
        )


class RequestHeaderFieldsTooLargeException(AppException):
    """431 Request Header Fields Too Large - The server is unwilling to process the request because its header fields are too large."""

    def __init__(
        self,
        detail: str = "Request Header Fields Too Large",
        code: str = "REQUEST_HEADER_FIELDS_TOO_LARGE",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_431_REQUEST_HEADER_FIELDS_TOO_LARGE,
            detail=detail,
            code=code,
            meta=meta,
        )


class UnavailableForLegalReasonsException(AppException):
    """451 Unavailable For Legal Reasons - The server is denying access to the resource as a consequence of a legal demand."""

    def __init__(
        self,
        detail: str = "Unavailable For Legal Reasons",
        code: str = "UNAVAILABLE_FOR_LEGAL_REASONS",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_451_UNAVAILABLE_FOR_LEGAL_REASONS,
            detail=detail,
            code=code,
            meta=meta,
        )


# ========================================================================
# 5xx Server Errors
# ========================================================================


class InternalServerErrorException(AppException):
    """500 Internal Server Error - A generic error message, given when an unexpected condition was encountered."""

    def __init__(
        self,
        detail: str = "Internal Server Error",
        code: str = "INTERNAL_SERVER_ERROR",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail,
            code=code,
            meta=meta,
        )


class NotImplementedException(AppException):
    """501 Not Implemented - The server either does not recognize the request method, or it lacks the ability to fulfill the request."""

    def __init__(
        self,
        detail: str = "Not Implemented",
        code: str = "NOT_IMPLEMENTED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=detail,
            code=code,
            meta=meta,
        )


class BadGatewayException(AppException):
    """502 Bad Gateway - The server was acting as a gateway or proxy and received an invalid response from the upstream server."""

    def __init__(
        self,
        detail: str = "Bad Gateway",
        code: str = "BAD_GATEWAY",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=detail,
            code=code,
            meta=meta,
        )


class ServiceUnavailableException(AppException):
    """503 Service Unavailable - The server is currently unavailable."""

    def __init__(
        self,
        detail: str = "Service Unavailable",
        code: str = "SERVICE_UNAVAILABLE",
        meta: Optional[Dict[str, Any]] = None,
        retry_after: Optional[int] = None,
    ) -> None:
        headers = {"Retry-After": str(retry_after)} if retry_after else None
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
            code=code,
            meta=meta,
            headers=headers,
        )


class GatewayTimeoutException(AppException):
    """504 Gateway Timeout - The server was acting as a gateway or proxy and did not receive a timely response from the upstream server."""

    def __init__(
        self,
        detail: str = "Gateway Timeout",
        code: str = "GATEWAY_TIMEOUT",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=detail,
            code=code,
            meta=meta,
        )


class HttpVersionNotSupportedException(AppException):
    """505 HTTP Version Not Supported - The server does not support the HTTP protocol version used in the request."""

    def __init__(
        self,
        detail: str = "HTTP Version Not Supported",
        code: str = "HTTP_VERSION_NOT_SUPPORTED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_505_HTTP_VERSION_NOT_SUPPORTED,
            detail=detail,
            code=code,
            meta=meta,
        )


class VariantAlsoNegotiatesException(AppException):
    """506 Variant Also Negotiates - Transparent content negotiation for the request results in a circular reference."""

    def __init__(
        self,
        detail: str = "Variant Also Negotiates",
        code: str = "VARIANT_ALSO_NEGOTIATES",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_506_VARIANT_ALSO_NEGOTIATES,
            detail=detail,
            code=code,
            meta=meta,
        )


class InsufficientStorageException(AppException):
    """507 Insufficient Storage - The server is unable to store the representation needed to complete the request."""

    def __init__(
        self,
        detail: str = "Insufficient Storage",
        code: str = "INSUFFICIENT_STORAGE",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_507_INSUFFICIENT_STORAGE,
            detail=detail,
            code=code,
            meta=meta,
        )


class LoopDetectedException(AppException):
    """508 Loop Detected - The server detected an infinite loop while processing the request."""

    def __init__(
        self,
        detail: str = "Loop Detected",
        code: str = "LOOP_DETECTED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_508_LOOP_DETECTED,
            detail=detail,
            code=code,
            meta=meta,
        )


class NotExtendedException(AppException):
    """510 Not Extended - Further extensions to the request are required for the server to fulfill it."""

    def __init__(
        self,
        detail: str = "Not Extended",
        code: str = "NOT_EXTENDED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_510_NOT_EXTENDED,
            detail=detail,
            code=code,
            meta=meta,
        )


class NetworkAuthenticationRequiredException(AppException):
    """511 Network Authentication Required - The client needs to authenticate to gain network access."""

    def __init__(
        self,
        detail: str = "Network Authentication Required",
        code: str = "NETWORK_AUTHENTICATION_REQUIRED",
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_511_NETWORK_AUTHENTICATION_REQUIRED,
            detail=detail,
            code=code,
            meta=meta,
        )


# ========================================================================
# Aliases for common exceptions (for backward compatibility)
# ========================================================================
ValidationException = UnprocessableEntityException
RateLimitExceededException = TooManyRequestsException
