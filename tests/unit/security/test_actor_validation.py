"""Test actor validation fixes for activation/deactivation use cases."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.admin_users.dto.request.auth import ActivateUserDTO, DeactivateUserDTO
from app.application.admin_users.use_cases.activate_user import ActivateUser
from app.application.admin_users.use_cases.deactivate_user import DeactivateAdminUserUseCase
from app.application.org_users.dto.request.activate import ActivateOrgUserDTO, DeactivateOrgUserDTO
from app.application.org_users.use_cases.activate_org_user import ActivateOrgUserUseCase
from app.application.org_users.use_cases.deactivate_org_user import DeactivateOrgUserUseCase
from app.domain.admin_users.entities import AdminUser
from app.domain.enums import AdminRoleEnum
from app.domain.org_users.entities import OrgUser


class TestActorValidationSecurityFixes:
    """Test that self-activation/deactivation is prevented."""

    def test_activate_user_dto_requires_actor(self):
        """Test ActivateUserDTO requires activated_by field."""
        # Should fail without activated_by
        with pytest.raises(ValueError):
            ActivateUserDTO()

        # Should work with required field
        dto = ActivateUserDTO(activated_by=1, reason="Test activation")
        assert dto.activated_by == 1
        assert dto.reason == "Test activation"

    def test_deactivate_user_dto_requires_actor(self):
        """Test DeactivateUserDTO requires deactivated_by field."""
        # Should fail without deactivated_by
        with pytest.raises(ValueError):
            DeactivateUserDTO()

        # Should work with required field
        dto = DeactivateUserDTO(deactivated_by=1, reason="Test deactivation")
        assert dto.deactivated_by == 1
        assert dto.reason == "Test deactivation"

    def test_activate_org_user_dto_requires_actor(self):
        """Test ActivateOrgUserDTO requires activated_by field."""
        # Should fail without activated_by
        with pytest.raises(ValueError):
            ActivateOrgUserDTO()

        # Should work with required field
        dto = ActivateOrgUserDTO(activated_by=1, reason="Test activation")
        assert dto.activated_by == 1
        assert dto.reason == "Test activation"

    def test_deactivate_org_user_dto_requires_actor(self):
        """Test DeactivateOrgUserDTO requires deactivated_by field."""
        # Should fail without deactivated_by
        with pytest.raises(ValueError):
            DeactivateOrgUserDTO()

        # Should work with required field
        dto = DeactivateOrgUserDTO(deactivated_by=1, reason="Test deactivation")
        assert dto.deactivated_by == 1
        assert dto.reason == "Test deactivation"

    @pytest.mark.asyncio
    async def test_admin_activate_user_prevents_self_activation(self):
        """Test admin cannot activate their own account."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateUser(mock_repository, mock_uow)

        # Create mock admin user
        admin_user = MagicMock(spec=AdminUser)
        admin_user.activate.return_value = (admin_user, MagicMock())
        mock_repository.get_by_id.return_value = admin_user

        # Test self-activation (should fail)
        payload = ActivateUserDTO(activated_by=123, reason="Self activation")

        with pytest.raises(ValueError, match="Users cannot activate their own accounts"):
            await use_case.execute(admin_id=123, payload=payload)

    @pytest.mark.asyncio
    async def test_admin_deactivate_user_prevents_self_deactivation(self):
        """Test admin cannot deactivate their own account."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = DeactivateAdminUserUseCase(mock_repository, mock_uow)

        # Create mock admin user
        admin_user = MagicMock(spec=AdminUser)
        admin_user.is_deleted = False
        admin_user.is_active = True
        admin_user.role = AdminRoleEnum.ADMIN
        admin_user.deactivate.return_value = (admin_user, MagicMock())
        mock_repository.get_by_id.return_value = admin_user
        mock_repository.count_admins_by_role.return_value = 2

        # Test self-deactivation (should fail)
        payload = DeactivateUserDTO(deactivated_by=123, reason="Self deactivation")

        with pytest.raises(ValueError, match="Users cannot deactivate their own accounts"):
            await use_case.execute(admin_id=123, payload=payload)

    @pytest.mark.asyncio
    async def test_org_activate_user_prevents_self_activation(self):
        """Test org user cannot activate their own account."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateOrgUserUseCase(mock_repository, mock_uow)

        # Create mock org user
        org_user = MagicMock(spec=OrgUser)
        org_user.activate.return_value = (org_user, MagicMock())
        mock_repository.get_by_id.return_value = org_user

        # Test self-activation (should fail)
        payload = ActivateOrgUserDTO(activated_by=456, reason="Self activation")

        with pytest.raises(ValueError, match="Users cannot activate their own accounts"):
            await use_case.execute(org_user_id=456, payload=payload)

    @pytest.mark.asyncio
    async def test_org_deactivate_user_prevents_self_deactivation(self):
        """Test org user cannot deactivate their own account."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = DeactivateOrgUserUseCase(mock_repository, mock_uow)

        # Create mock org user
        org_user = MagicMock(spec=OrgUser)
        org_user.is_deleted = False
        org_user.is_active = True
        org_user.soft_delete.return_value = (org_user, MagicMock())
        mock_repository.get_by_id.return_value = org_user

        # Test self-deactivation (should fail)
        payload = DeactivateOrgUserDTO(deactivated_by=456, reason="Self deactivation")

        with pytest.raises(ValueError, match="Users cannot deactivate their own accounts"):
            await use_case.execute(org_user_id=456, payload=payload)

    @pytest.mark.asyncio
    async def test_admin_activate_user_validates_actor_exists(self):
        """Test activation validates that actor exists."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateUser(mock_repository, mock_uow)

        # Create mock admin user (target)
        target_admin = MagicMock(spec=AdminUser)
        target_admin.activate.return_value = (target_admin, MagicMock())

        # Mock repository to return target but not actor
        mock_repository.get_by_id.side_effect = [
            target_admin,  # First call: target user
            None  # Second call: actor not found
        ]

        # Test with non-existent actor
        payload = ActivateUserDTO(activated_by=999, reason="Test activation")

        with pytest.raises(ValueError, match="Actor with ID 999 not found"):
            await use_case.execute(admin_id=123, payload=payload)

    @pytest.mark.asyncio
    async def test_admin_activate_user_validates_actor_active(self):
        """Test activation validates that actor is active."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateUser(mock_repository, mock_uow)

        # Create mock admin users
        target_admin = MagicMock(spec=AdminUser)
        target_admin.activate.return_value = (target_admin, MagicMock())

        inactive_actor = MagicMock(spec=AdminUser)
        inactive_actor.is_active = False

        # Mock repository to return target and inactive actor
        mock_repository.get_by_id.side_effect = [
            target_admin,  # First call: target user
            inactive_actor  # Second call: inactive actor
        ]

        # Test with inactive actor
        payload = ActivateUserDTO(activated_by=999, reason="Test activation")

        with pytest.raises(ValueError, match="Actor with ID 999 is not active"):
            await use_case.execute(admin_id=123, payload=payload)

    @pytest.mark.asyncio
    async def test_admin_activate_user_successful_with_valid_actor(self):
        """Test activation succeeds with valid different actor."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateUser(mock_repository, mock_uow)

        # Create mock admin users
        target_admin = MagicMock(spec=AdminUser)
        target_admin.activate.return_value = (target_admin, MagicMock())

        active_actor = MagicMock(spec=AdminUser)
        active_actor.is_active = True

        # Mock repository to return target and active actor
        mock_repository.get_by_id.side_effect = [
            target_admin,  # First call: target user
            active_actor  # Second call: active actor
        ]

        # Test with valid different actor
        payload = ActivateUserDTO(activated_by=999, reason="Test activation")

        # Should not raise any exception
        result = await use_case.execute(admin_id=123, payload=payload)

        # Verify the activation was called with correct actor ID
        target_admin.activate.assert_called_once_with(999)
        assert result is not None
