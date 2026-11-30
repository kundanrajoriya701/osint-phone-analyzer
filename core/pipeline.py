from adapters.runner import run_all_adapters
from core.metadata import extract_metadata
from core.scoring import calculate_risk_score
from db.audit import AuditLogger
from db.cache import LookupCache


async def analyze_number(
    raw_number: str,
    purpose: str = "Authorized OSINT triage",
    default_region: str = "IN",
    use_cache: bool = True,
) -> dict:
    """Run metadata extraction, async OSINT adapters, risk scoring, caching, and audit logging."""
    meta = extract_metadata(raw_number, default_region=default_region)
    cache = LookupCache()
    audit = AuditLogger()

    key = meta.parsed.e164 or raw_number.strip()

    if use_cache:
        cached = cache.get(key)
        if cached:
            audit.log_query(
                key,
                cached["risk"]["score"],
                cached["risk"]["level"],
                purpose=purpose,
                cache_hit=True,
            )
            return {**cached, "cache_hit": True}

    adapters = await run_all_adapters(meta)
    risk = calculate_risk_score(meta, adapters)

    payload = {
        "metadata": meta.model_dump(),
        "adapters": [a.model_dump() for a in adapters],
        "risk": risk.model_dump(),
    }

    if use_cache:
        cache.set(key, payload)

    audit.log_query(key, risk.score, risk.level, purpose=purpose, cache_hit=False)
    return {**payload, "cache_hit": False}