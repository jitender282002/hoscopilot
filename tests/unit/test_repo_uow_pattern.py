from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.infrastructure.admin_users.repository_impl import AdminUserRepositoryImpl


@pytest.mark.asyncio
async def test_repository_uses_uow_session_mock():
    # Mock session factory
    mock_session = AsyncMock()
    mock_session_factory = MagicMock(
        return_value=AsyncMock(__aenter__=AsyncMock(return_value=mock_session), __aexit__=AsyncMock()))

    # Mock dependencies
    mock_password_service = MagicMock()
    mock_jwt_service = MagicMock()

    repo = AdminUserRepositoryImpl(mock_session_factory, mock_password_service, mock_jwt_service)

    # We patch where it is imported in the repository file
    with patch("app.infrastructure.admin_users.repository_impl.get_current_session", return_value=uow_session):
        # Configure session.get to return None to avoid mapper errors
        uow_session.get.return_value = None

        # Call a method that uses _get_session
        await repo.get_by_id(1)

        # Verify uow_session was used
        uow_session.get.assert_called_once()

        # Verify factory was NOT used
        mock_session_factory.assert_not_called()


@pytest.mark.asyncio
async def test_repository_uses_factory_when_no_uow():
    # Mock session factory
    mock_session = AsyncMock()
    mock_session_factory = MagicMock(
        return_value=AsyncMock(__aenter__=AsyncMock(return_value=mock_session), __aexit__=AsyncMock()))

    # Mock dependencies
    mock_password_service = MagicMock()
    mock_jwt_service = MagicMock()

    repo = AdminUserRepositoryImpl(mock_session_factory, mock_password_service, mock_jwt_service)

    with patch("app.infrastructure.admin_users.repository_impl.get_current_session", return_value=None):
        # Configure session.get to return None to avoid mapper errors
        mock_session.get.return_value = None

        # Call a method
        await repo.get_by_id(1)

        # Verify factory WAS used
        mock_session_factory.assert_called_once()

        # Verify session was used
        mock_session.get.assert_called_once()
