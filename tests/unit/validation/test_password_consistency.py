"""Test password validation consistency across all DTOs."""

import pytest

from app.application.admin_users.dto.request.auth import ChangePasswordDTO, ResetPasswordDTO
from app.application.admin_users.dto.request.create import CreateAdminDTO
from app.application.org_users.dto.request.auth import ChangeOrgUserPasswordDTO
from app.application.org_users.dto.request.password_reset import ResetPasswordDTO as OrgResetPasswordDTO
from app.core.validation.password import validate_password_strength, PasswordValidationError


class TestPasswordValidationConsistency:
    """Test that all password-related DTOs enforce the same validation rules."""

    def test_centralized_validator_requirements(self):
        """Test the centralized password validator enforces all 5 requirements."""
        # Valid password
        valid_password = "SecurePass123!"
        assert validate_password_strength(valid_password) == valid_password

        # Test each requirement individually
        # 1. Minimum length
        with pytest.raises(PasswordValidationError, match="at least 8 characters"):
            validate_password_strength("Short1!")

        # 2. Uppercase letter
        with pytest.raises(PasswordValidationError, match="uppercase letter"):
            validate_password_strength("lowercase123!")

        # 3. Lowercase letter
        with pytest.raises(PasswordValidationError, match="lowercase letter"):
            validate_password_strength("UPPERCASE123!")

        # 4. Digit
        with pytest.raises(PasswordValidationError, match="number"):
            validate_password_strength("NoDigits!")

        # 5. Special character
        with pytest.raises(PasswordValidationError, match="special character"):
            validate_password_strength("NoSpecial123")

    def test_create_admin_dto_validation(self):
        """Test CreateAdminDTO enforces all 5 requirements."""
        # Valid password
        valid_data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "SecurePass123!"
        }
        dto = CreateAdminDTO(**valid_data)
        assert dto.password == "SecurePass123!"

        # Test invalid passwords
        invalid_passwords = [
            ("Short1!", "at least 8 characters"),
            ("lowercase123!", "uppercase letter"),
            ("UPPERCASE123!", "lowercase letter"),
            ("NoDigits!", "number"),
            ("NoSpecial123", "special character")
        ]

        for password, expected_error in invalid_passwords:
            with pytest.raises(ValueError, match=expected_error):
                CreateAdminDTO(**{**valid_data, "password": password})

    def test_change_password_dto_validation(self):
        """Test ChangePasswordDTO enforces all 5 requirements."""
        valid_data = {
            "current_password": "OldPass123!",
            "new_password": "SecurePass123!",
            "confirm_password": "SecurePass123!"
        }
        dto = ChangePasswordDTO(**valid_data)
        assert dto.new_password == "SecurePass123!"

        # Test invalid passwords
        invalid_passwords = [
            ("Short1!", "at least 8 characters"),
            ("lowercase123!", "uppercase letter"),
            ("UPPERCASE123!", "lowercase letter"),
            ("NoDigits!", "number"),
            ("NoSpecial123", "special character")
        ]

        for password, expected_error in invalid_passwords:
            with pytest.raises(ValueError, match=expected_error):
                ChangePasswordDTO(**{**valid_data, "new_password": password, "confirm_password": password})

    def test_reset_password_dto_validation(self):
        """Test ResetPasswordDTO enforces all 5 requirements."""
        valid_data = {
            "token": "a" * 64,  # Valid token length
            "new_password": "SecurePass123!",
            "confirm_password": "SecurePass123!"
        }
        dto = ResetPasswordDTO(**valid_data)
        assert dto.new_password == "SecurePass123!"

        # Test invalid passwords
        invalid_passwords = [
            ("Short1!", "at least 8 characters"),
            ("lowercase123!", "uppercase letter"),
            ("UPPERCASE123!", "lowercase letter"),
            ("NoDigits!", "number"),
            ("NoSpecial123", "special character")
        ]

        for password, expected_error in invalid_passwords:
            with pytest.raises(ValueError, match=expected_error):
                ResetPasswordDTO(**{**valid_data, "new_password": password, "confirm_password": password})

    def test_org_change_password_dto_validation(self):
        """Test ChangeOrgUserPasswordDTO enforces all 5 requirements."""
        valid_data = {
            "current_password": "OldPass123!",
            "new_password": "SecurePass123!",
            "confirm_password": "SecurePass123!"
        }
        dto = ChangeOrgUserPasswordDTO(**valid_data)
        assert dto.new_password == "SecurePass123!"

        # Test invalid passwords
        invalid_passwords = [
            ("Short1!", "at least 8 characters"),
            ("lowercase123!", "uppercase letter"),
            ("UPPERCASE123!", "lowercase letter"),
            ("NoDigits!", "number"),
            ("NoSpecial123", "special character")
        ]

        for password, expected_error in invalid_passwords:
            with pytest.raises(ValueError, match=expected_error):
                ChangeOrgUserPasswordDTO(**{**valid_data, "new_password": password, "confirm_password": password})

    def test_org_reset_password_dto_validation(self):
        """Test org ResetPasswordDTO enforces all 5 requirements."""
        valid_data = {
            "token": "a" * 64,  # Valid token length
            "new_password": "SecurePass123!",
            "confirm_password": "SecurePass123!"
        }
        dto = OrgResetPasswordDTO(**valid_data)
        assert dto.new_password == "SecurePass123!"

        # Test invalid passwords
        invalid_passwords = [
            ("Short1!", "at least 8 characters"),
            ("lowercase123!", "uppercase letter"),
            ("UPPERCASE123!", "lowercase letter"),
            ("NoDigits!", "number"),
            ("NoSpecial123", "special character")
        ]

        for password, expected_error in invalid_passwords:
            with pytest.raises(ValueError, match=expected_error):
                OrgResetPasswordDTO(**{**valid_data, "new_password": password, "confirm_password": password})

    def test_password_confirmation_validation(self):
        """Test that password confirmation works correctly across all DTOs."""
        dtos_with_confirmation = [
            (ChangePasswordDTO, {"current_password": "OldPass123!", "new_password": "SecurePass123!",
                                 "confirm_password": "DifferentPass123!"}),
            (ResetPasswordDTO,
             {"token": "a" * 64, "new_password": "SecurePass123!", "confirm_password": "DifferentPass123!"}),
            (ChangeOrgUserPasswordDTO, {"current_password": "OldPass123!", "new_password": "SecurePass123!",
                                        "confirm_password": "DifferentPass123!"}),
            (OrgResetPasswordDTO,
             {"token": "a" * 64, "new_password": "SecurePass123!", "confirm_password": "DifferentPass123!"})
        ]

        for dto_class, data in dtos_with_confirmation:
            with pytest.raises(ValueError, match="Passwords do not match"):
                dto_class(**data)

    def test_all_dtos_use_same_validation_logic(self):
        """Test that all DTOs use identical validation by testing the same passwords."""
        # Test valid password works for all DTOs
        valid_password = "SecurePass123!"

        dtos = [
            CreateAdminDTO(username="test", email="test@example.com", password=valid_password),
            ChangePasswordDTO(current_password="OldPass123!", new_password=valid_password,
                              confirm_password=valid_password),
            ResetPasswordDTO(token="a" * 64, new_password=valid_password, confirm_password=valid_password),
            ChangeOrgUserPasswordDTO(current_password="OldPass123!", new_password=valid_password,
                                     confirm_password=valid_password),
            OrgResetPasswordDTO(token="a" * 64, new_password=valid_password, confirm_password=valid_password)
        ]

        # All should accept the valid password
        for dto in dtos:
            assert valid_password in [dto.password, dto.new_password]

        # Test invalid passwords are rejected by all DTOs
        invalid_passwords = ["Short1!", "lowercase123!", "UPPERCASE123!", "NoDigits!", "NoSpecial123"]

        for invalid_password in invalid_passwords:
            with pytest.raises(ValueError):
                CreateAdminDTO(username="test", email="test@example.com", password=invalid_password)

            with pytest.raises(ValueError):
                ChangePasswordDTO(current_password="OldPass123!", new_password=invalid_password,
                                  confirm_password=invalid_password)

            with pytest.raises(ValueError):
                ResetPasswordDTO(token="a" * 64, new_password=invalid_password, confirm_password=invalid_password)

            with pytest.raises(ValueError):
                ChangeOrgUserPasswordDTO(current_password="OldPass123!", new_password=invalid_password,
                                         confirm_password=invalid_password)

            with pytest.raises(ValueError):
                OrgResetPasswordDTO(token="a" * 64, new_password=invalid_password, confirm_password=invalid_password)
