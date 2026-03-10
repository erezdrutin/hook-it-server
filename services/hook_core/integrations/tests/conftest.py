from unittest.mock import AsyncMock, patch

import pytest


@pytest.fixture
def mock_nango_token():
    """Mock NangoClient.get_access_token to return a fake token."""
    with patch(
        "common.nango_client.client.NangoClient.get_access_token",
        new_callable=AsyncMock,
        return_value="fake-access-token",
    ) as mock:
        yield mock
