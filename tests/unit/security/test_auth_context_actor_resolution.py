"""Test auth context actor resolution approach."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.admin_users.dto.request.auth import ActivateUserDTO, DeactivateUserDTO
from app.application.admin_users.use_cases.activate_user import ActivateUser
from app.application.admin_users.use_cases.deactivate_user import DeactivateAdminUserUseCase
from app.application.org_users.dto.request.activate import ActivateOrgUserDTO, DeactivateOrgUserDTO
from app.application.org_users.use_cases.activate_org_user import ActivateOrgUserUseCase
from app.application.org_users.use_cases.deactivate_org_user import DeactivateOrgUserUseCase
from app.core.auth.context import AuthContext, require_authenticated_admin, require_authenticated_org_user
from app.domain.admin_users.entities import AdminUser
from app.domain.enums import AdminRoleEnum
from app.domain.org_users.entities import OrgUser


class TestAuthContextActorResolution:
    """Test that actor_id is properly resolved from auth context."""

    def test_auth_context_helpers(self):
        """Test AuthContext helper methods."""
        # Mock request with no auth context
        mock_request = MagicMock()

        # Test when no admin user is set
        assert AuthContext.get_current_admin_id(mock_request) is None
        assert AuthContext.get_current_admin_user(mock_request) is None

        # Test when no org user is set
        assert AuthContext.get_current_org_user_id(mock_request) is None
        assert AuthContext.get_current_org_user(mock_request) is None

        # Test when admin user is set
        mock_request.state.current_admin_id = 123
        assert AuthContext.get_current_admin_id(mock_request) == 123
        assert AuthContext.get_actor_id_for_admin_operations(mock_request) == 123

        # Test when org user is set
        mock_request.state.current_org_user_id = 456
        assert AuthContext.get_current_org_user_id(mock_request) == 456
        assert AuthContext.get_actor_id_for_org_operations(mock_request) == 456

    def test_require_authenticated_admin_success(self):
        """Test require_authenticated_admin succeeds when admin is authenticated."""
        mock_request = MagicMock()
        mock_request.state.current_admin_id = 123

        result = require_authenticated_admin(mock_request)
        assert result == 123

    def test_require_authenticated_admin_failure(self):
        """Test require_authenticated_admin fails when no admin is authenticated."""
        mock_request = MagicMock()
        # No current_admin_id set

        with pytest.raises(ValueError, match="No authenticated admin user found"):
            require_authenticated_admin(mock_request)

    def test_require_authenticated_org_user_success(self):
        """Test require_authenticated_org_user succeeds when org user is authenticated."""
        mock_request = MagicMock()
        mock_request.state.current_org_user_id = 456

        result = require_authenticated_org_user(mock_request)
        assert result == 456

    def test_require_authenticated_org_user_failure(self):
        """Test require_authenticated_org_user fails when no org user is authenticated."""
        mock_request = MagicMock()
        # No current_org_user_id set

        with pytest.raises(ValueError, match="No authenticated org user found"):
            require_authenticated_org_user(mock_request)

    def test_dtos_no_longer_require_actor_fields(self):
        """Test DTOs no longer have actor fields."""
        # ActivateUserDTO should only require reason (optional)
        dto = ActivateUserDTO()
        assert dto.reason is None

        dto_with_reason = ActivateUserDTO(reason="Test activation")
        assert dto_with_reason.reason == "Test activation"

        # DeactivateUserDTO should only require reason (optional)
        dto = DeactivateUserDTO()
        assert dto.reason is None

        dto_with_reason = DeactivateUserDTO(reason="Test deactivation")
        assert dto_with_reason.reason == "Test deactivation"

    def test_org_dtos_no_longer_require_actor_fields(self):
        """Test org DTOs no longer have actor fields."""
        # ActivateOrgUserDTO should only require reason (optional)
        dto = ActivateOrgUserDTO()
        assert dto.reason is None

        dto_with_reason = ActivateOrgUserDTO(reason="Test activation")
        assert dto_with_reason.reason == "Test activation"

        # DeactivateOrgUserDTO should only require reason (optional)
        dto = DeactivateOrgUserDTO()
        assert dto.reason is None

        dto_with_reason = DeactivateOrgUserDTO(reason="Test deactivation")
        assert dto_with_reason.reason == "Test deactivation"

    @pytest.mark.asyncio
    async def test_admin_activate_user_with_auth_context_actor(self):
        """Test admin activation with actor_id from auth context."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateUser(mock_repository, mock_uow)

        # Create mock admin user
        admin_user = MagicMock(spec=AdminUser)
        admin_user.activate.return_value = (admin_user, MagicMock())
        mock_repository.get_by_id.return_value = admin_user

        # Test with actor_id from auth context
        payload = ActivateUserDTO(reason="Test activation")
        actor_id = 999  # This would come from auth context

        result = await use_case.execute(admin_id=123, payload=payload, actor_id=actor_id)

        # Verify the activation was called with correct actor ID
        admin_user.activate.assert_called_once_with(actor_id)
        assert result is not None

    @pytest.mark.asyncio
    async def test_admin_deactivate_user_with_auth_context_actor(self):
        """Test admin deactivation with actor_id from auth context."""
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

        # Test with actor_id from auth context
        payload = DeactivateUserDTO(reason="Test deactivation")
        actor_id = 999  # This would come from auth context

        result = await use_case.execute(admin_id=123, payload=payload, actor_id=actor_id)

        # Verify the deactivation was called with correct actor ID
        admin_user.deactivate.assert_called_once_with(actor_id)
        assert result is not None

    @pytest.mark.asyncio
    async def test_org_activate_user_with_auth_context_actor(self):
        """Test org user activation with actor_id from auth context."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateOrgUserUseCase(mock_repository, mock_uow)

        # Create mock org user
        org_user = MagicMock(spec=OrgUser)
        org_user.activate.return_value = (org_user, MagicMock())
        mock_repository.get_by_id.return_value = org_user

        # Test with actor_id from auth context
        payload = ActivateOrgUserDTO(reason="Test activation")
        actor_id = 456  # This would come from auth context

        result = await use_case.execute(org_user_id=123, payload=payload, actor_id=actor_id)

        # Verify the activation was called with correct actor ID
        org_user.activate.assert_called_once_with(actor_id)
        assert result is not None

    @pytest.mark.asyncio
    async def test_org_deactivate_user_with_auth_context_actor(self):
        """Test org user deactivation with actor_id from auth context."""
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

        # Test with actor_id from auth context
        payload = DeactivateOrgUserDTO(reason="Test deactivation")
        actor_id = 456  # This would come from auth context

        result = await use_case.execute(org_user_id=123, payload=payload, actor_id=actor_id)

        # Verify the deactivation was called with correct actor ID
        org_user.soft_delete.assert_called_once_with(actor_id=actor_id)
        assert result is not None

    @pytest.mark.asyncio
    async def test_self_activation_still_prevented_with_auth_context(self):
        """Test that self-activation is still prevented with auth context approach."""
        # Setup
        mock_repository = AsyncMock()
        mock_uow = AsyncMock()
        use_case = ActivateUser(mock_repository, mock_uow)

        # Create mock admin user
        admin_user = MagicMock(spec=AdminUser)
        admin_user.activate.return_value = (admin_user, MagicMock())
        mock_repository.get_by_id.return_value = admin_user

        # Test self-activation (should still fail)
        payload = ActivateUserDTO(reason="Self activation")
        actor_id = 123  # Same as target admin_id

        with pytest.raises(ValueError, match="Users cannot activate their own accounts"):
            await use_case.execute(admin_id=123, payload=payload, actor_id=actor_id)

    @pytest.mark.asyncio
    async def test_self_deactivation_still_prevented_with_auth_context(self):
        """Test that self-deactivation is still prevented with auth context approach."""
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

        # Test self-deactivation (should still fail)
        payload = DeactivateUserDTO(reason="Self deactivation")
        actor_id = 123  # Same as target admin_id

        with pytest.raises(ValueError, match="Users cannot deactivate their own accounts"):
            await use_case.execute(admin_id=123, payload=payload, actor_id=actor_id)
