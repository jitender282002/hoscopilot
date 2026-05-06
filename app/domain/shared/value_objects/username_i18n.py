"""Internationalization support for usernames with Unicode and locale-aware validation."""

import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Set, Optional, Tuple


@dataclass
class LocaleConfig:
    """Configuration for username validation in different locales."""

    locale_code: str
    allowed_chars: str
    forbidden_chars: str
    min_length: int
    max_length: int
    patterns: Dict[str, str]  # Common patterns for this locale
    reserved_words: Set[str]


class UsernameInternationalizationService:
    """Service for handling international username requirements."""

    def __init__(self):
        self.locale_configs = self._initialize_locale_configs()
        self.unicode_normalizer = unicodedata.normalize

    def _initialize_locale_configs(self) -> Dict[str, LocaleConfig]:
        """Initialize locale-specific username configurations."""
        configs = {
            # English (US/UK)
            "en": LocaleConfig(
                locale_code="en",
                allowed_chars=r"a-zA-Z0-9._-",
                forbidden_chars=r"",
                min_length=3,
                max_length=50,
                patterns={
                    "name_pattern": r"^[a-z]+_[a-z]+$",
                    "branded_pattern": r"^(the|real|iam)_[a-z]+$",
                },
                reserved_words={"admin", "root", "system", "test", "user", "api"},
            ),
            # Spanish
            "es": LocaleConfig(
                locale_code="es",
                allowed_chars=r"a-zA-Z0-9áéíóúñü._-",
                forbidden_chars=r"",
                min_length=3,
                max_length=50,
                patterns={
                    "name_pattern": r"^[a-záéíóúñü]+_[a-záéíóúñü]+$",
                },
                reserved_words={"admin", "raíz", "sistema", "usuario", "prueba"},
            ),
            # French
            "fr": LocaleConfig(
                locale_code="fr",
                allowed_chars=r"a-zA-Z0-9àâäéèêëïîôöùûüÿç._-",
                forbidden_chars=r"",
                min_length=3,
                max_length=50,
                patterns={
                    "name_pattern": r"^[a-zàâäéèêëïîôöùûüÿç]+_[a-zàâäéèêëïîôöùûüÿç]+$",
                },
                reserved_words={"admin", "racine", "système", "utilisateur", "test"},
            ),
            # German
            "de": LocaleConfig(
                locale_code="de",
                allowed_chars=r"a-zA-Z0-9äöüß._-",
                forbidden_chars=r"",
                min_length=3,
                max_length=50,
                patterns={
                    "name_pattern": r"^[a-zäöüß]+_[a-zäöüß]+$",
                },
                reserved_words={"admin", "wurzel", "system", "benutzer", "test"},
            ),
            # Japanese (Romaji support)
            "ja": LocaleConfig(
                locale_code="ja",
                allowed_chars=r"a-zA-Z0-9._-",
                forbidden_chars=r"",
                min_length=3,
                max_length=50,
                patterns={
                    "name_pattern": r"^[a-z]+_[a-z]+$",
                },
                reserved_words={"admin", "admin", "system", "user", "test"},
            ),
            # Arabic (with transliteration support)
            "ar": LocaleConfig(
                locale_code="ar",
                allowed_chars=r"a-zA-Z0-9._-",
                forbidden_chars=r"",
                min_length=3,
                max_length=50,
                patterns={
                    "name_pattern": r"^[a-z]+_[a-z]+$",
                },
                reserved_words={"admin", "system", "user", "test"},
            ),
        }

        return configs

    def normalize_username(self, username: str, locale: str = "en") -> str:
        """
        Normalize username according to locale rules.

        Args:
            username: Raw username input
            locale: Locale code for normalization rules

        Returns:
            Normalized username
        """
        config = self.locale_configs.get(locale, self.locale_configs["en"])

        # Unicode normalization
        normalized = self.unicode_normalizer("NFKD", username)

        # Remove diacritics for locales that support it
        if locale in ["en", "ja", "ar"]:  # Locales that prefer ASCII
            normalized = "".join(c for c in normalized if not unicodedata.combining(c))

        # Convert to lowercase and strip
        normalized = normalized.lower().strip()

        # Replace spaces with underscores
        normalized = re.sub(r"\s+", "_", normalized)

        # Remove forbidden characters
        if config.forbidden_chars:
            normalized = re.sub(
                f"[{re.escape(config.forbidden_chars)}]", "", normalized
            )

        # Only keep allowed characters
        allowed_pattern = f"[{re.escape(config.allowed_chars)}]"
        normalized = "".join(c for c in normalized if re.match(allowed_pattern, c))

        return normalized

    def validate_username_international(
        self, username: str, locale: str = "en"
    ) -> Tuple[bool, List[str]]:
        """
        Validate username according to international rules.

        Args:
            username: Username to validate
            locale: Locale code for validation rules

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        config = self.locale_configs.get(locale, self.locale_configs["en"])
        errors = []

        # Length validation
        if len(username) < config.min_length:
            errors.append(
                f"Username must be at least {config.min_length} characters long"
            )

        if len(username) > config.max_length:
            errors.append(
                f"Username must be no more than {config.max_length} characters long"
            )

        # Character validation
        allowed_pattern = f"^[{re.escape(config.allowed_chars)}]+$"
        if not re.match(allowed_pattern, username):
            errors.append(f"Username contains invalid characters for locale '{locale}'")

        # Forbidden characters
        if config.forbidden_chars and re.search(
            f"[{re.escape(config.forbidden_chars)}]", username
        ):
            errors.append(
                f"Username contains forbidden characters for locale '{locale}'"
            )

        # Reserved words
        if username.lower() in config.reserved_words:
            errors.append(f"Username '{username}' is reserved in locale '{locale}'")

        # Pattern validation (if specified)
        if "name_pattern" in config.patterns:
            if not re.match(config.patterns["name_pattern"], username):
                # This is optional - just log it, don't fail validation
                pass

        # International specific validations
        if locale == "ar":
            # Arabic-specific validations
            if re.search(r"[hj]", username):  # Characters that look like Arabic
                errors.append(
                    "Username contains characters that may confuse Arabic readers"
                )

        if locale == "ja":
            # Japanese-specific validations
            if re.search(r"[lr]", username):  # L/R confusion in Japanese
                errors.append(
                    "Username contains characters that may confuse Japanese readers"
                )

        return len(errors) == 0, errors

    def get_locale_suggestions(
        self, base_name: str, locale: str = "en", count: int = 5
    ) -> List[str]:
        """
        Get locale-appropriate username suggestions.

        Args:
            base_name: Base name for suggestions
            locale: Locale code
            count: Number of suggestions to return

        Returns:
            List of locale-appropriate username suggestions
        """
        config = self.locale_configs.get(locale, self.locale_configs["en"])

        # Normalize base name
        normalized = self.normalize_username(base_name, locale)

        suggestions = []

        # Locale-specific prefixes
        locale_prefixes = {
            "en": ["the", "real", "iam"],
            "es": ["el", "real", "soy"],
            "fr": ["le", "vrai", "je"],
            "de": ["der", "echt", "ich"],
            "ja": ["the", "real", "watashi"],
            "ar": ["the", "real", "ana"],
        }

        # Locale-specific suffixes
        locale_suffixes = {
            "en": ["user", "dev", "pro"],
            "es": ["usuario", "dev", "pro"],
            "fr": ["utilisateur", "dev", "pro"],
            "de": ["benutzer", "dev", "pro"],
            "ja": ["user", "dev", "pro"],
            "ar": ["user", "dev", "pro"],
        }

        # Generate suggestions
        prefixes = locale_prefixes.get(locale, locale_prefixes["en"])
        suffixes = locale_suffixes.get(locale, locale_suffixes["en"])

        for prefix in prefixes[:2]:
            suggestion = f"{prefix}_{normalized}"
            if self._is_valid_suggestion(suggestion, locale):
                suggestions.append(suggestion)

        for suffix in suffixes[:2]:
            suggestion = f"{normalized}_{suffix}"
            if self._is_valid_suggestion(suggestion, locale):
                suggestions.append(suggestion)

        # Add number suffix
        suggestion = f"{normalized}{len(normalized) * 7}"
        if self._is_valid_suggestion(suggestion, locale):
            suggestions.append(suggestion)

        return suggestions[:count]

    def _is_valid_suggestion(self, suggestion: str, locale: str) -> bool:
        """Check if a suggestion is valid for the given locale."""
        is_valid, errors = self.validate_username_international(suggestion, locale)
        return is_valid

    def detect_locale_from_username(self, username: str) -> Optional[str]:
        """
        Attempt to detect the locale of a username based on character patterns.

        Args:
            username: Username to analyze

        Returns:
            Detected locale code or None if uncertain
        """
        # Check for locale-specific characters
        if re.search(r"[áéíóúñü]", username.lower()):
            return "es"
        elif re.search(r"[àâäéèêëïîôöùûüÿç]", username.lower()):
            return "fr"
        elif re.search(r"[äöüß]", username.lower()):
            return "de"

        # Check for locale-specific patterns
        if re.search(r"^(el|soy|real)_", username.lower()):
            return "es"
        elif re.search(r"^(le|je|vrai)_", username.lower()):
            return "fr"
        elif re.search(r"^(der|ich|echt)_", username.lower()):
            return "de"

        # Default to English
        return "en"

    def get_supported_locales(self) -> List[str]:
        """Get list of supported locale codes."""
        return list(self.locale_configs.keys())

    def add_custom_locale(self, config: LocaleConfig) -> None:
        """
        Add a custom locale configuration.

        Args:
            config: Locale configuration to add
        """
        self.locale_configs[config.locale_code] = config
