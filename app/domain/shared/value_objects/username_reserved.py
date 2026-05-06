"""Reserved username words and patterns for enterprise-grade username validation."""

import re
from typing import Set, List

# System reserved words
SYSTEM_RESERVED: Set[str] = {
    # Admin/System
    "admin",
    "administrator",
    "root",
    "system",
    "sys",
    "api",
    "www",
    "web",
    "mail",
    "email",
    "ftp",
    "ssh",
    "ssl",
    "tls",
    "dns",
    "dhcp",
    "test",
    "dev",
    "staging",
    "prod",
    "production",
    "demo",
    "sample",
    # Common services
    "login",
    "logout",
    "auth",
    "oauth",
    "sso",
    "2fa",
    "mfa",
    "security",
    "support",
    "help",
    "info",
    "about",
    "contact",
    "terms",
    "privacy",
    "legal",
    "docs",
    "documentation",
    "blog",
    "news",
    "updates",
    # Technical terms
    "null",
    "undefined",
    "true",
    "false",
    "config",
    "settings",
    "options",
    "database",
    "db",
    "cache",
    "redis",
    "queue",
    "worker",
    "server",
    "client",
    "user",
    "users",
    "group",
    "groups",
    "role",
    "roles",
    # Network/Infrastructure
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "255.255.255.255",
    "broadcast",
    "gateway",
    "router",
    "switch",
    "firewall",
    "proxy",
    "cdn",
    "cloud",
    # File/Path patterns
    "index",
    "home",
    "default",
    "main",
    "app",
    "application",
    "service",
    "static",
    "assets",
    "media",
    "files",
    "upload",
    "download",
    "temp",
    # Status/Actions
    "active",
    "inactive",
    "enabled",
    "disabled",
    "online",
    "offline",
    "available",
    "unavailable",
    "busy",
    "away",
    "hidden",
    "visible",
    # Common attacks/malicious patterns
    "sql",
    "xss",
    "csrf",
    "script",
    "hack",
    "exploit",
    "malware",
    "virus",
}

# Patterns that should be blocked (regex)
BLOCKED_PATTERNS: List[re.Pattern] = [
    # Consecutive special characters
    re.compile(r"[._-]{3,}"),  # 3+ consecutive dots/underscores/hyphens
    re.compile(r"^[._-]"),  # Starting with special character
    re.compile(r"[._-]$"),  # Ending with special character
    # Number-heavy patterns (potential system IDs)
    re.compile(r"^\d{5,}$"),  # 5+ consecutive numbers at start
    # Repeating characters
    re.compile(r"(.)\1{3,}"),  # 4+ consecutive same characters
    # Suspicious patterns
    re.compile(r"(admin|root|test|dev|api|www|system|sys).{0,5}\1", re.IGNORECASE),
]

# Profanity filter (basic list - expand as needed)
PROFANITY_FILTER: Set[str] = {
    # Basic list of questionable/inappropriate terms
    "damn",
    "bad",
    "hate",
    "stupid",
    "fake",
    "spam",
    "bot",
    "scam",
    "trash",
    "abuse",
    "fool",
    "idiot",
    "kill",
    "murder",
    "die",
    "death",
    "attack",
    "terror",
    "bomb",
    "gun",
    "drug",
    "sex",
    "porn",
    "xxx",
    "nude",
    "naked",
}


def is_reserved_username(username: str) -> tuple[bool, str]:
    """
    Check if username is reserved or matches blocked patterns.

    Returns:
        tuple: (is_blocked, reason)
    """
    username_lower = username.lower()

    # Check exact reserved words
    if username_lower in SYSTEM_RESERVED:
        return True, f"Username '{username}' is a reserved system word"

    # Check blocked patterns
    for pattern in BLOCKED_PATTERNS:
        if pattern.match(username_lower):
            return True, f"Username contains invalid pattern: {pattern.pattern}"

    # Check profanity (basic)
    if username_lower in PROFANITY_FILTER:
        return True, "Username contains inappropriate content"

    return False, ""


def get_username_suggestions(base_name: str) -> List[str]:
    """
    Generate alternative username suggestions based on a base name.

    Args:
        base_name: The desired username (may be taken/invalid)

    Returns:
        List of available username suggestions
    """
    base_clean = re.sub(r"[^a-z0-9]", "", base_name.lower())
    suggestions = []

    # Add numbers
    suggestions.extend(
        [
            f"{base_clean}1",
            f"{base_clean}2",
            f"{base_clean}01",
            f"{base_clean}2024",
        ]
    )

    # Add common suffixes
    suggestions.extend(
        [
            f"{base_clean}_user",
            f"{base_clean}_dev",
            f"{base_clean}_official",
            f"{base_clean}_real",
        ]
    )

    # Add prefixes
    suggestions.extend(
        [
            f"the_{base_clean}",
            f"iam_{base_clean}",
            f"real_{base_clean}",
        ]
    )

    return suggestions[:8]  # Return top 8 suggestions
