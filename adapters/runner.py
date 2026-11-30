import asyncio
from typing import List

from adapters.base import AdapterResult, BaseAdapter
from adapters.dorks import PublicDorkAdapter
from adapters.reputation import ReputationAdapter
from core.metadata import PhoneMetadata


DEFAULT_ADAPTERS: List[BaseAdapter] = [
    PublicDorkAdapter(),
    ReputationAdapter(),
]


async def run_all_adapters(
    metadata: PhoneMetadata,
    adapters: List[BaseAdapter] | None = None,
) -> List[AdapterResult]:
    """Execute all OSINT adapters concurrently with graceful error handling."""
    active_adapters = adapters if adapters is not None else DEFAULT_ADAPTERS

    tasks = [adapter.lookup(metadata) for adapter in active_adapters]
    raw_results = await asyncio.gather(*tasks, return_exceptions=True)

    results: List[AdapterResult] = []
    for adapter, outcome in zip(active_adapters, raw_results):
        if isinstance(outcome, Exception):
            results.append(
                AdapterResult(
                    adapter_name=adapter.name,
                    success=False,
                    error=f"Unhandled adapter exception: {outcome}",
                )
            )
        else:
            results.append(outcome)

    return results