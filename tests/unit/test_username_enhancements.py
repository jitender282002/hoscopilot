"""Comprehensive tests for enhanced username functionality."""

import re
from datetime import datetime

import pytest

from app.domain.shared.value_objects.username import Username
from app.domain.shared.value_objects.username_analytics import UsernameAnalyticsService
from app.domain.shared.value_objects.username_i18n import (
    UsernameInternationalizationService,
)
from app.domain.shared.value_objects.username_reserved import (
    is_reserved_username,
    get_username_suggestions,
)
from app.domain.shared.value_objects.username_search import UsernameSearchService


class TestUsernameEnhancements:
    """Test enhanced username functionality."""

    def test_reserved_words_blocking(self):
        """Test that reserved words are properly blocked."""
        # System reserved words
        assert is_reserved_username("admin")[0]
        assert is_reserved_username("root")[0]
        assert is_reserved_username("api")[0]
        assert is_reserved_username("www")[0]

        # Pattern blocking
        assert is_reserved_username("admin123admin")[0]  # Repeating admin
        assert is_reserved_username("___test")[0]  # Starting with underscores
        assert is_reserved_username("test___")[0]  # Ending with underscores
        assert is_reserved_username("12345")[0]  # All numbers

        # Valid usernames
        assert not is_reserved_username("john_doe")[0]
        assert not is_reserved_username("user123")[0]
        assert not is_reserved_username("the_real_user")[0]

    def test_username_suggestions(self):
        """Test username suggestion generation."""
        suggestions = get_username_suggestions("john")

        assert len(suggestions) > 0
        assert all(isinstance(s, str) for s in suggestions)
        assert all(len(s) >= 3 for s in suggestions)
        assert all(re.match(r"^[a-z0-9_-]+$", s) for s in suggestions)

        # Check for expected patterns
        suggestion_str = ", ".join(suggestions)
        assert "john1" in suggestion_str or "john01" in suggestion_str
        assert "john_user" in suggestion_str or "john_dev" in suggestion_str

    def test_username_with_validation(self):
        """Test username creation with validation feedback."""
        # Valid username
        username, suggestions = Username.create_with_validation("john_doe")
        assert username is not None
        assert username.value == "john_doe"
        assert suggestions == []

        # Invalid username (reserved)
        username, suggestions = Username.create_with_validation("admin")
        assert username is None
        assert len(suggestions) > 0

    def test_username_error_with_suggestions(self):
        """Test that username errors include suggestions."""
        with pytest.raises(ValueError) as exc_info:
            Username("admin")

        error_message = str(exc_info.value)
        assert "Suggestions:" in error_message
        assert "admin1" in error_message or "the_admin" in error_message


class TestUsernameAnalytics:
    """Test username analytics functionality."""

    def setup_method(self):
        """Set up analytics service."""
        self.analytics = UsernameAnalyticsService()

    def test_single_username_analysis(self):
        """Test analysis of a single username."""
        analysis = self.analytics.analyze_username("john_doe123")

        assert analysis["username"] == "john_doe123"
        assert analysis["length"] == 11
        assert "letters" in analysis["character_types"]
        assert "numbers" in analysis["character_types"]
        assert len(analysis["patterns"]) > 0
        assert "security_flags" in analysis
        assert 0 <= analysis["readability_score"] <= 100
        assert 0 <= analysis["uniqueness_score"] <= 100

    def test_security_analysis(self):
        """Test security analysis of usernames."""
        # Random-like username
        analysis = self.analytics.analyze_username("x9k2m8p1")
        assert analysis["security_flags"]["is_random_like"]

        # Personal info
        analysis = self.analytics.analyze_username("john1990")
        assert analysis["security_flags"]["has_personal_info"]

        # Guessable username
        analysis = self.analytics.analyze_username("user123")
        assert analysis["security_flags"]["is_guessable"]

        # Risk score
        assert 0 <= analysis["security_flags"]["risk_score"] <= 100

    def test_batch_analytics(self):
        """Test batch analysis of usernames."""
        usernames = ["john_doe", "jane_smith", "user123", "admin_test", "x9k2m8p1"]
        analytics = self.analytics.batch_analyze(usernames)

        assert analytics.total_usernames == 5
        assert analytics.average_length > 0
        assert len(analytics.length_distribution) > 0
        assert len(analytics.character_usage) > 0
        assert len(analytics.pattern_distribution) > 0

    def test_intelligent_suggestions(self):
        """Test intelligent username suggestions."""
        suggestions = self.analytics.get_username_suggestions("john", count=5)

        assert len(suggestions) > 0
        assert all(isinstance(s, str) for s in suggestions)
        assert all(len(s) >= 3 for s in suggestions)

        # Check for variety in suggestions
        suggestion_types = set()
        for suggestion in suggestions:
            if suggestion.endswith(str(datetime.now().year % 100)):
                suggestion_types.add("number")
            elif "_" in suggestion:
                suggestion_types.add("underscore")
            else:
                suggestion_types.add("simple")

        assert len(suggestion_types) > 1  # Should have variety


class TestUsernameInternationalization:
    """Test username internationalization functionality."""

    def setup_method(self):
        """Set up i18n service."""
        self.i18n = UsernameInternationalizationService()

    def test_locale_normalization(self):
        """Test username normalization for different locales."""
        # English (basic)
        assert self.i18n.normalize_username("JohnDoe", "en") == "johndoe"
        assert self.i18n.normalize_username("John Doe", "en") == "john_doe"

        # Spanish (should preserve accents in Spanish locale)
        spanish_name = self.i18n.normalize_username("JoséMaría", "es")
        assert "jos" in spanish_name and "mar" in spanish_name

        # French
        french_name = self.i18n.normalize_username("François", "fr")
        assert "francois" in french_name.lower()

    def test_locale_validation(self):
        """Test username validation for different locales."""
        # English validation
        is_valid, errors = self.i18n.validate_username_international("john_doe", "en")
        assert is_valid
        assert len(errors) == 0

        # Invalid username
        is_valid, errors = self.i18n.validate_username_international("ab", "en")
        assert not is_valid
        assert "at least 3 characters" in str(errors)

        # Reserved word validation
        is_valid, errors = self.i18n.validate_username_international("admin", "en")
        assert not is_valid
        assert "reserved" in str(errors).lower()

    def test_locale_suggestions(self):
        """Test locale-specific username suggestions."""
        # English suggestions
        suggestions = self.i18n.get_locale_suggestions("john", "en", count=3)
        assert len(suggestions) > 0
        assert any(s.startswith("the_") for s in suggestions)

        # Spanish suggestions
        suggestions = self.i18n.get_locale_suggestions("juan", "es", count=3)
        assert len(suggestions) > 0
        assert any(s.startswith("el_") for s in suggestions) or any(
            s.startswith("soy_") for s in suggestions
        )

    def test_locale_detection(self):
        """Test automatic locale detection."""
        # Spanish detection
        locale = self.i18n.detect_locale_from_username("josé_garcía")
        assert locale == "es"

        # French detection
        locale = self.i18n.detect_locale_from_username("françois_martin")
        assert locale == "fr"

        # German detection
        locale = self.i18n.detect_locale_from_username("müller_hans")
        assert locale == "de"

        # Default to English
        locale = self.i18n.detect_locale_from_username("john_doe")
        assert locale == "en"


class TestUsernameSearch:
    """Test username search functionality."""

    def setup_method(self):
        """Set up search service."""
        self.search = UsernameSearchService()
        self.usernames = [
            "john_doe",
            "jane_smith",
            "john_smith",
            "admin_user",
            "test_user",
            "developer_pro",
            "the_real_john",
            "john123",
        ]

    def test_exact_search(self):
        """Test exact username search."""
        results = self.search.search_usernames("john_doe", self.usernames)

        assert len(results) >= 1
        assert results[0].username == "john_doe"
        assert results[0].match_type == "exact"
        assert results[0].relevance_score == 1.0

    def test_partial_search(self):
        """Test partial username search."""
        results = self.search.search_usernames("john", self.usernames)

        assert len(results) >= 2  # john_doe, john_smith, the_real_john, john123
        assert all("john" in result.username.lower() for result in results)
        assert all(result.relevance_score > 0.5 for result in results)

    def test_fuzzy_search(self):
        """Test fuzzy username search."""
        results = self.search.search_usernames("jon_doe", self.usernames)  # Typo

        assert len(results) >= 1
        assert results[0].username == "john_doe"  # Should match closest
        assert results[0].match_type in ["fuzzy", "partial"]

    def test_similar_usernames(self):
        """Test finding similar usernames."""
        similar = self.search.find_similar_usernames("john", self.usernames)

        assert len(similar) > 0
        assert all("john" in result.username.lower() for result in similar)
        assert all(result.relevance_score > 0.4 for result in similar)

    def test_typo_corrections(self):
        """Test typo correction suggestions."""
        corrections = self.search.suggest_corrections("jon_doe", self.usernames)

        assert len(corrections) > 0
        assert "john_doe" in corrections  # Most likely correction

    def test_batch_search(self):
        """Test batch username search."""
        queries = ["john", "admin", "developer"]
        results = self.search.batch_search(queries, self.usernames)

        assert len(results) == 3
        assert all(len(result_list) > 0 for result_list in results.values())
        assert "john_doe" in [r.username for r in results["john"]]


class TestUsernamePerformance:
    """Test username performance characteristics."""

    def test_large_batch_analytics(self):
        """Test analytics performance with large datasets."""
        analytics = UsernameAnalyticsService()

        # Generate large dataset
        usernames = [f"user{i}_{j}" for i in range(100) for j in range(10)]

        import time

        start_time = time.time()
        result = analytics.batch_analyze(usernames)
        end_time = time.time()

        # Should complete within reasonable time
        assert end_time - start_time < 5.0  # 5 seconds max
        assert result.total_usernames == 1000

    def test_large_search_performance(self):
        """Test search performance with large datasets."""
        search = UsernameSearchService()

        # Generate large dataset
        usernames = [f"user{i}_{j}" for i in range(500) for j in range(10)]

        import time

        start_time = time.time()
        results = search.search_usernames("user123", usernames)
        end_time = time.time()

        # Should complete within reasonable time
        assert end_time - start_time < 2.0  # 2 seconds max
        assert len(results) > 0


if __name__ == "__main__":
    pytest.main([__file__])
