"""Tests for token service."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.core.exceptions import TokenRevokedError
from app.domain.auth.interfaces.token_blacklist_service import ITokenBlacklistService
from app.domain.auth.services.token_service import TokenService
from app.domain.auth.value_objects import TokenType


@pytest.fixture
def mock_settings():
    return Settings(
        JWT_ALGORITHM="HS256",
        JWT_SECRET_KEY="test-secret-key",
        JWT_ACCESS_TOKEN_EXPIRE_SECONDS=1800,  # 30 minutes
        JWT_REFRESH_TOKEN_EXPIRE_DAYS=7,
    )


@pytest.fixture
def mock_blacklist_service():
    service = AsyncMock(spec=ITokenBlacklistService)
    service.is_blacklisted.return_value = False
    service.blacklist_token.return_value = True
    service.blacklist_user_tokens.return_value = True
    return service


@pytest.fixture
def token_service(mock_settings, mock_blacklist_service):
    return TokenService(
        settings=mock_settings,
        token_blacklist=mock_blacklist_service,
    )


@pytest.mark.asyncio
async def test_create_token(token_service, mock_blacklist_service):
    # Test creating an access token
    user_id = str(uuid4())
    token = await token_service.create_token(
        subject={"sub": user_id, "username": "testuser"},
        token_type=TokenType.ACCESS,
        custom_claim="test"
    )

    assert isinstance(token, str)
    assert len(token.split(".")) == 3  # JWT has 3 parts


@pytest.mark.asyncio
async def test_verify_token_valid(token_service, mock_blacklist_service):
    # Create a token
    user_id = str(uuid4())
    token = await token_service.create_token(
        subject={"sub": user_id},
        token_type=TokenType.ACCESS
    )

    # Verify the token
    payload = await token_service.verify_token(token)

    assert payload["sub"] == user_id
    assert payload["type"] == TokenType.ACCESS.value


@pytest.mark.asyncio
async def test_verify_token_blacklisted(token_service, mock_blacklist_service):
    # Create a token
    token = await token_service.create_token(
        subject={"sub": str(uuid4())},
        token_type=TokenType.ACCESS
    )

    # Mock blacklist to return True (token is blacklisted)
    mock_blacklist_service.is_blacklisted.return_value = True

    # Should raise TokenRevokedError
    with pytest.raises(TokenRevokedError):
        await token_service.verify_token(token)


@pytest.mark.asyncio
async def test_revoke_token(token_service, mock_blacklist_service):
    # Create a token
    token = await token_service.create_token(
        subject={"sub": str(uuid4())},
        token_type=TokenType.ACCESS
    )

    # Revoke the token
    result = await token_service.revoke_token(token, reason="test_revoke")

    assert result is True
    mock_blacklist_service.blacklist_token.assert_called_once()


@pytest.mark.asyncio
async def test_revoke_all_tokens(token_service, mock_blacklist_service):
    user_id = str(uuid4())

    # Revoke all tokens for user
    result = await token_service.revoke_all_tokens(user_id, reason="test_revoke_all")

    assert result is True
    mock_blacklist_service.blacklist_user_tokens.assert_called_once_with(
        user_id=user_id,
        reason="test_revoke_all"
    )


@pytest.mark.asyncio
async def test_get_token_expiration(token_service):
    # Create a token with 1 hour expiration
    token = await token_service.create_token(
        subject={"sub": str(uuid4())},
        token_type=TokenType.ACCESS,
        expires_delta=timedelta(hours=1)
    )

    # Get expiration
    expiration = token_service.get_token_expiration(token)

    # Should be within 1 hour from now
    assert expiration is not None
    now = datetime.now(timezone.utc)
    assert expiration > now
    assert expiration <= now + timedelta(hours=1, minutes=1)  # 1 minute buffer
