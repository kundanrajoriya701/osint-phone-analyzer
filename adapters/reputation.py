import os
import aiohttp

from adapters.base import AdapterResult, BaseAdapter, EvidenceItem
from core.metadata import PhoneMetadata


class ReputationAdapter(BaseAdapter):
    name = "reputation_check"

    async def lookup(self, metadata: PhoneMetadata) -> AdapterResult:
        if not metadata.parsed.is_valid or not metadata.parsed.e164:
            return AdapterResult(
                adapter_name=self.name,
                success=False,
                error="Invalid phone number; skipped reputation check.",
            )

        evidence = []

        # 1. Offline structural heuristics
        if metadata.line_type == "VOIP":
            evidence.append(
                EvidenceItem(
                    source=self.name,
                    category="line_type_risk",
                    signal="Number is classified as VoIP (higher abuse/burner likelihood).",
                    confidence="high",
                )
            )
        elif metadata.line_type == "PREMIUM_RATE":
            evidence.append(
                EvidenceItem(
                    source=self.name,
                    category="line_type_risk",
                    signal="Number is classified as Premium Rate.",
                    confidence="high",
                )
            )

        # 2. Optional live API enrichment (graceful degradation if key is absent)
        api_key = os.getenv("REPUTATION_API_KEY")
        api_url = os.getenv("REPUTATION_API_URL")

        if api_key and api_url:
            try:
                timeout = aiohttp.ClientTimeout(total=8)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    params = {"api_key": api_key, "phone": metadata.parsed.e164}
                    async with session.get(api_url, params=params) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            if data.get("valid") is False:
                                evidence.append(
                                    EvidenceItem(
                                        source=self.name,
                                        category="api_validation",
                                        signal="External reputation API flagged number as inactive/invalid.",
                                        confidence="medium",
                                    )
                                )
                        else:
                            return AdapterResult(
                                adapter_name=self.name,
                                success=False,
                                evidence=evidence,
                                error=f"External API returned HTTP {resp.status}",
                            )
            except Exception as exc:
                return AdapterResult(
                    adapter_name=self.name,
                    success=False,
                    evidence=evidence,
                    error=f"External API request failed: {exc}",
                )
        else:
            evidence.append(
                EvidenceItem(
                    source=self.name,
                    category="enrichment_status",
                    signal="Offline heuristics completed (no external REPUTATION_API_KEY configured).",
                    confidence="low",
                )
            )

        return AdapterResult(adapter_name=self.name, success=True, evidence=evidence)