import uuid
from unittest.mock import AsyncMock, patch

import pytest

from common.supabase_client.client import SupabaseClient
from common.supabase_client.exceptions import AuthenticationError


@pytest.fixture
def supabase_client():
    return SupabaseClient(url="https://test.supabase.co", key="test-key")


@pytest.mark.asyncio
async def test_verify_token_valid(supabase_client):
    mock_claims = {"sub": str(uuid.uuid4()), "email": "test@example.com", "role": "authenticated"}

    with patch("common.supabase_client.client.acreate_client") as mock_create:
        mock_client = AsyncMock()
        mock_client.auth.get_claims = AsyncMock(return_value=mock_claims)
        mock_create.return_value = mock_client

        result = await supabase_client.verify_token("valid-token")

        assert result == mock_claims
        mock_client.auth.get_claims.assert_called_once_with(jwt="valid-token")


@pytest.mark.asyncio
async def test_verify_token_invalid(supabase_client):
    with patch("common.supabase_client.client.acreate_client") as mock_create:
        mock_client = AsyncMock()
        mock_client.auth.get_claims = AsyncMock(return_value=None)
        mock_create.return_value = mock_client

        with pytest.raises(AuthenticationError, match="Invalid or expired token"):
            await supabase_client.verify_token("invalid-token")


@pytest.mark.asyncio
async def test_verify_token_expired(supabase_client):
    with patch("common.supabase_client.client.acreate_client") as mock_create:
        mock_client = AsyncMock()
        mock_client.auth.get_claims = AsyncMock(return_value=None)
        mock_create.return_value = mock_client

        with pytest.raises(AuthenticationError, match="Invalid or expired token"):
            await supabase_client.verify_token("expired-token")


@pytest.mark.asyncio
async def test_client_caching(supabase_client):
    with patch("common.supabase_client.client.acreate_client") as mock_create:
        mock_client = AsyncMock()
        mock_client.auth.get_claims = AsyncMock(return_value={"sub": str(uuid.uuid4())})
        mock_create.return_value = mock_client

        await supabase_client.verify_token("token1")
        await supabase_client.verify_token("token2")

        mock_create.assert_called_once()
