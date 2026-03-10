from typing import Any

import aiohttp


async def fetch_all_pages(
    session: aiohttp.ClientSession,
    url: str,
    headers: dict,
    params: dict[str, str] | None = None,
    page_token_key: str = "pageToken",
    next_page_token_key: str = "nextPageToken",
) -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    page_token: str | None = None
    base_params = params or {}

    while True:
        request_params = {**base_params}
        if page_token:
            request_params[page_token_key] = page_token

        async with session.get(url, headers=headers, params=request_params) as resp:
            resp.raise_for_status()
            data = await resp.json()

        pages.append(data)

        page_token = data.get(next_page_token_key)
        if not page_token:
            break

    return pages
