"""A script to generate a global connection to GWS via Nango, used by "async_gws_client" in order to fetch details that
are not exposed directly via Reseller API and requires an administrator permissions such as fetching user<>license
mapping at an organization level, etc."""

import asyncio
import webbrowser

from common.async_gws_client.licenses.consts import NANGO_CONNECTION_ID, NANGO_INTEGRATION_ID
from common.nango_client import NangoClient
from services.wedigg_core.settings import settings


async def setup_gws_connection(client: NangoClient) -> None:
    if await client.connection_exists(NANGO_CONNECTION_ID, NANGO_INTEGRATION_ID):
        print(f"Connection '{NANGO_CONNECTION_ID}' already exists.")
        return

    webbrowser.open(client.oauth_url(NANGO_CONNECTION_ID, NANGO_INTEGRATION_ID, public_key=settings.nango_public_key))
    input("Press Enter once you've completed the OAuth flow...")

    if not await client.connection_exists(NANGO_CONNECTION_ID, NANGO_INTEGRATION_ID):
        raise RuntimeError(f"Connection '{NANGO_CONNECTION_ID}' not found after OAuth — check the Nango dashboard.")
    print(f"Connection '{NANGO_CONNECTION_ID}' established successfully.")


async def main():
    client = NangoClient(secret_key=settings.nango_secret_key)
    await setup_gws_connection(client)


if __name__ == "__main__":
    asyncio.run(main())
