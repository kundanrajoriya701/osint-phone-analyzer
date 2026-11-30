from urllib.parse import quote_plus

from adapters.base import AdapterResult, BaseAdapter, EvidenceItem
from core.metadata import PhoneMetadata


class PublicDorkAdapter(BaseAdapter):
    name = "public_dork_generator"

    async def lookup(self, metadata: PhoneMetadata) -> AdapterResult:
        if not metadata.parsed.is_valid or not metadata.parsed.e164:
            return AdapterResult(
                adapter_name=self.name,
                success=False,
                error="Invalid phone number; skipped dork generation.",
            )

        e164 = metadata.parsed.e164
        intl = metadata.parsed.international or e164
        nat = metadata.parsed.national or e164

        dork_templates = [
            (
                "general_web",
                "Exact-match public web mentions across formats",
                f'"{e164}" OR "{intl}" OR "{nat}"',
            ),
            (
                "scam_reports",
                "Public scam, spam, and fraud complaint forums",
                f'("{e164}" OR "{nat}") (scam OR fraud OR spam OR complaint)',
            ),
            (
                "public_listings",
                "Public business directories and classified listings",
                f'("{e164}" OR "{nat}") (site:justdial.com OR site:indiamart.com OR site:sulekha.com)',
            ),
            (
                "social_mentions",
                "Publicly indexed social profiles and posts",
                f'("{e164}" OR "{nat}") (site:linkedin.com OR site:facebook.com OR site:x.com)',
            ),
        ]

        evidence = []
        for category, description, query in dork_templates:
            search_url = f"https://www.google.com/search?q={quote_plus(query)}"
            evidence.append(
                EvidenceItem(
                    source=self.name,
                    category=category,
                    signal=description,
                    confidence="low",
                    url=search_url,
                )
            )

        return AdapterResult(adapter_name=self.name, success=True, evidence=evidence)