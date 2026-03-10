import asyncio
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

C = TypeVar("C")  # credentials
R = TypeVar("R")  # per-provider result
T = TypeVar("T")  # merged response


class BaseAggregator(ABC, Generic[C, R, T]):
    """Abstract aggregator that orchestrates multi-provider data fetching and merging.

    Subclasses define:
      - get_all: which providers to call and how to call them.
      - merge:   how to combine provider results (priority ordering, dedup).

    sync() is the public entry point; it calls get_all then merge.
    """

    @abstractmethod
    async def get_all(self, credentials: C) -> dict[str, R]:
        """Fetch from all configured providers in parallel.

        Returns a provider_name -> result mapping. Providers that raise are
        excluded from the result rather than propagating the error.
        """

    @abstractmethod
    def merge(self, provider_results: dict[str, R]) -> T:
        """Combine provider results into a single unified response.

        Implementations define the priority order: iterating providers from
        lowest to highest priority means higher-priority results overwrite
        lower-priority ones for duplicate keys.
        """

    async def sync(self, credentials: C) -> T:
        return self.merge(await self.get_all(credentials))

    @staticmethod
    async def _gather(coroutines: dict[str, object]) -> dict[str, object]:
        """Run coroutines in parallel and return successful results keyed by name."""
        if not coroutines:
            return {}
        names = list(coroutines.keys())
        results = await asyncio.gather(*coroutines.values(), return_exceptions=True)
        return {name: result for name, result in zip(names, results) if not isinstance(result, Exception)}
