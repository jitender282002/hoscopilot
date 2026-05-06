"""Tests for the improved mock settings functionality."""

import os
from unittest.mock import patch

import pytest

from app.core.mock_settings import (
    MockSettings,
    MockSettingsConfig,
    get_mock_settings,
    create_mock_settings_with_overrides,
    get_safe_settings,
)


class TestMockSettingsConfig:
    """Test the MockSettingsConfig dataclass."""

    def test_default_values(self):
        """Test that default values are properly set."""
        config = MockSettingsConfig()

        assert config.ENABLE_HYBRID_AUTH is True
        assert config.ENABLE_CSRF_PROTECTION is True
        assert config.COOKIE_ACCESS_TOKEN_NAME == "access_token"
        assert config.PROJECT_NAME == "Acuron.AI Backend"
        assert config.VERSION == "1.0.0"
        assert config.JWT_ACCESS_TOKEN_EXPIRE_SECONDS == 900

    def test_list_initialization(self):
        """Test that list defaults are properly initialized."""
        config = MockSettingsConfig()

        assert isinstance(config.CORS_ORIGINS, list)
        assert len(config.CORS_ORIGINS) > 0
        assert isinstance(config.ALLOWED_HOSTS, list)
        assert len(config.ALLOWED_HOSTS) > 0


class TestMockSettings:
    """Test the MockSettings class."""

    def test_basic_attributes(self):
        """Test basic attribute access."""
        mock_settings = MockSettings()

        assert mock_settings.ENABLE_HYBRID_AUTH is True
        assert mock_settings.ENABLE_CSRF_PROTECTION is True
        assert mock_settings.COOKIE_ACCESS_TOKEN_NAME == "access_token"
        assert mock_settings.PROJECT_NAME == "Acuron.AI Backend"
        assert mock_settings.VERSION == "1.0.0"

    def test_validation(self):
        """Test setting validation."""
        # Test with invalid port
        config = MockSettingsConfig()
        config.PORT = 99999  # Invalid port
        mock_settings = MockSettings(config)

        # Should be corrected to a valid port
        assert 1 <= mock_settings.PORT <= 65535

    def test_environment_override(self):
        """Test environment variable overrides."""
        with patch.dict(os.environ, {"ACURON_ENABLE_HYBRID_AUTH": "false"}):
            mock_settings = MockSettings()
            assert mock_settings.ENABLE_HYBRID_AUTH is False

        with patch.dict(os.environ, {"ACURON_PORT": "9000"}):
            mock_settings = MockSettings()
            assert mock_settings.PORT == 9000

        with patch.dict(
            os.environ, {"ACURON_CORS_ORIGINS": "http://test.com,https://api.test.com"}
        ):
            mock_settings = MockSettings()
            assert "http://test.com" in mock_settings.CORS_ORIGINS
            assert "https://api.test.com" in mock_settings.CORS_ORIGINS

    def test_get_all_settings(self):
        """Test getting all settings as dictionary."""
        mock_settings = MockSettings()
        all_settings = mock_settings.get_all_settings()

        assert isinstance(all_settings, dict)
        assert "ENABLE_HYBRID_AUTH" in all_settings
        assert "PROJECT_NAME" in all_settings
        assert all_settings["ENABLE_HYBRID_AUTH"] is True

    def test_validate_required_settings(self):
        """Test validation of required settings."""
        mock_settings = MockSettings()

        # Test with existing settings
        required = {"ENABLE_HYBRID_AUTH", "PROJECT_NAME", "VERSION"}
        results = mock_settings.validate_required_settings(required)

        assert all(results.values())  # All should be True

        # Test with missing setting
        required = {"ENABLE_HYBRID_AUTH", "NONEXISTENT_SETTING"}
        results = mock_settings.validate_required_settings(required)

        assert results["ENABLE_HYBRID_AUTH"] is True
        assert results["NONEXISTENT_SETTING"] is False

    def test_get_setting_info(self):
        """Test getting detailed information about a setting."""
        mock_settings = MockSettings()

        info = mock_settings.get_setting_info("ENABLE_HYBRID_AUTH")

        assert info["name"] == "ENABLE_HYBRID_AUTH"
        assert info["value"] is True
        assert info["type"] == "bool"
        assert info["source"] in ("mock_default", "environment")
        assert info["validated"] is True

        # Test with nonexistent setting
        info = mock_settings.get_setting_info("NONEXISTENT_SETTING")
        assert "error" in info
        assert info["source"] == "error"

    def test_attribute_error(self):
        """Test that accessing nonexistent attributes raises AttributeError."""
        mock_settings = MockSettings()

        with pytest.raises(AttributeError):
            _ = mock_settings.NONEXISTENT_SETTING


class TestMockSettingsFunctions:
    """Test the mock settings utility functions."""

    def test_get_mock_settings_singleton(self):
        """Test that get_mock_settings returns the same instance."""
        instance1 = get_mock_settings()
        instance2 = get_mock_settings()

        assert instance1 is instance2

    def test_create_mock_settings_with_overrides(self):
        """Test creating mock settings with custom overrides."""
        overrides = {
            "ENABLE_HYBRID_AUTH": False,
            "PROJECT_NAME": "Custom Project",
            "PORT": 9999,
        }

        mock_settings = create_mock_settings_with_overrides(overrides)

        assert mock_settings.ENABLE_HYBRID_AUTH is False
        assert mock_settings.PROJECT_NAME == "Custom Project"
        assert mock_settings.PORT == 9999

        # Other settings should still have defaults
        assert mock_settings.ENABLE_CSRF_PROTECTION is True
        assert mock_settings.VERSION == "1.0.0"

    def test_create_mock_settings_with_invalid_overrides(self):
        """Test creating mock settings with invalid override keys."""
        overrides = {
            "ENABLE_HYBRID_AUTH": False,
            "INVALID_SETTING": "value",
        }

        # Should not raise an error, just log a warning
        mock_settings = create_mock_settings_with_overrides(overrides)

        assert mock_settings.ENABLE_HYBRID_AUTH is False
        # Invalid setting should be ignored

    def test_get_safe_settings(self):
        """Test getting safe settings for documentation/testing."""
        safe_settings = get_safe_settings()

        assert isinstance(safe_settings, MockSettings)
        assert safe_settings.ENABLE_HYBRID_AUTH is True
        assert safe_settings.ENABLE_CSRF_PROTECTION is True
        assert safe_settings.COOKIE_SECURE is True
        assert safe_settings.DEBUG is False
        assert safe_settings.PROJECT_NAME == "Acuron.AI Backend"


class TestMockSettingsValidation:
    """Test specific validation scenarios."""

    def test_email_validation(self):
        """Test email format validation."""
        config = MockSettingsConfig()
        config.ALERT_EMAIL = "invalid-email"

        mock_settings = MockSettings(config)

        # Should be corrected to a valid email
        assert "@" in mock_settings.ALERT_EMAIL
        assert "." in mock_settings.ALERT_EMAIL

    def test_boolean_validation(self):
        """Test boolean setting validation."""
        config = MockSettingsConfig()
        config.ENABLE_HYBRID_AUTH = "not-a-boolean"

        mock_settings = MockSettings(config)

        # Should be converted to boolean
        assert isinstance(mock_settings.ENABLE_HYBRID_AUTH, bool)

    def test_list_validation(self):
        """Test list setting validation."""
        config = MockSettingsConfig()
        config.CORS_ORIGINS = []  # Empty list

        mock_settings = MockSettings(config)

        # Should not be empty for critical settings
        assert len(mock_settings.CORS_ORIGINS) > 0

    def test_negative_values_validation(self):
        """Test validation of negative values."""
        config = MockSettingsConfig()
        config.JWT_ACCESS_TOKEN_EXPIRE_SECONDS = -100
        config.PORT = -1

        mock_settings = MockSettings(config)

        # Should be corrected to non-negative values
        assert mock_settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS >= 0
        assert mock_settings.PORT >= 1


class TestEnvironmentOverrides:
    """Test environment variable override functionality."""

    def test_boolean_env_override(self):
        """Test boolean environment variable override."""
        test_cases = [
            ("true", True),
            ("1", True),
            ("yes", True),
            ("on", True),
            ("enabled", True),
            ("false", False),
            ("0", False),
            ("no", False),
            ("off", False),
            ("disabled", False),
        ]

        for env_value, expected in test_cases:
            with patch.dict(os.environ, {"ACURON_ENABLE_HYBRID_AUTH": env_value}):
                mock_settings = MockSettings()
                assert mock_settings.ENABLE_HYBRID_AUTH is expected

    def test_integer_env_override(self):
        """Test integer environment variable override."""
        with patch.dict(os.environ, {"ACURON_PORT": "9000"}):
            mock_settings = MockSettings()
            assert mock_settings.PORT == 9000
            assert isinstance(mock_settings.PORT, int)

    def test_list_env_override(self):
        """Test list environment variable override."""
        with patch.dict(
            os.environ, {"ACURON_CORS_ORIGINS": "http://test1.com,http://test2.com"}
        ):
            mock_settings = MockSettings()
            assert "http://test1.com" in mock_settings.CORS_ORIGINS
            assert "http://test2.com" in mock_settings.CORS_ORIGINS
            assert isinstance(mock_settings.CORS_ORIGINS, list)

    def test_invalid_env_override(self):
        """Test handling of invalid environment variable values."""
        with patch.dict(os.environ, {"ACURON_PORT": "not-a-number"}):
            mock_settings = MockSettings()
            # Should fall back to default value
            assert isinstance(mock_settings.PORT, int)
            assert mock_settings.PORT != 0  # Should be a valid port

    def test_env_override_precedence(self):
        """Test that environment overrides take precedence."""
        config = MockSettingsConfig()
        config.ENABLE_HYBRID_AUTH = False  # Set in config

        with patch.dict(os.environ, {"ACURON_ENABLE_HYBRID_AUTH": "true"}):
            mock_settings = MockSettings(config)
            # Environment should override config
            assert mock_settings.ENABLE_HYBRID_AUTH is True


if __name__ == "__main__":
    pytest.main([__file__])
