import asyncio

from adapters.base import AdapterResult, BaseAdapter
from adapters.dorks import PublicDorkAdapter
from adapters.reputation import ReputationAdapter
from adapters.runner import run_all_adapters
from core.metadata import PhoneMetadata, extract_metadata


def test_public_dork_adapter_valid_number():
    meta = extract_metadata("+91 98100 00000")
    adapter = PublicDorkAdapter()

    result = asyncio.run(adapter.lookup(meta))

    assert result.adapter_name == "public_dork_generator"
    assert result.success is True
    assert result.error is None
    assert len(result.evidence) == 4

    categories = {item.category for item in result.evidence}
    assert categories == {
        "general_web",
        "scam_reports",
        "public_listings",
        "social_mentions",
    }
    assert all(
        item.url and item.url.startswith("https://www.google.com/search?q=")
        for item in result.evidence
    )


def test_public_dork_adapter_invalid_number():
    meta = extract_metadata("12345")
    adapter = PublicDorkAdapter()

    result = asyncio.run(adapter.lookup(meta))

    assert result.success is False
    assert result.error is not None
    assert result.evidence == []


def test_reputation_adapter_offline_mobile(monkeypatch):
    monkeypatch.delenv("REPUTATION_API_KEY", raising=False)
    monkeypatch.delenv("REPUTATION_API_URL", raising=False)

    meta = extract_metadata("+91 98100 00000")
    adapter = ReputationAdapter()

    result = asyncio.run(adapter.lookup(meta))

    assert result.adapter_name == "reputation_check"
    assert result.success is True
    assert any(item.category == "enrichment_status" for item in result.evidence)


def test_reputation_adapter_flags_voip(monkeypatch):
    monkeypatch.delenv("REPUTATION_API_KEY", raising=False)
    monkeypatch.delenv("REPUTATION_API_URL", raising=False)

    meta = extract_metadata("+91 98100 00000")
    voip_meta = PhoneMetadata(**{**meta.model_dump(), "line_type": "VOIP"})

    adapter = ReputationAdapter()
    result = asyncio.run(adapter.lookup(voip_meta))

    assert result.success is True
    voip_signals = [item for item in result.evidence if item.category == "line_type_risk"]
    assert len(voip_signals) == 1
    assert voip_signals[0].confidence == "high"


def test_reputation_adapter_invalid_number():
    meta = extract_metadata("12345")
    adapter = ReputationAdapter()

    result = asyncio.run(adapter.lookup(meta))

    assert result.success is False
    assert result.error is not None


def test_run_all_adapters_default():
    meta = extract_metadata("+91 98100 00000")

    results = asyncio.run(run_all_adapters(meta))

    assert len(results) == 2
    assert all(r.success is True for r in results)
    assert {r.adapter_name for r in results} == {
        "public_dork_generator",
        "reputation_check",
    }


def test_run_all_adapters_handles_unhandled_exception():
    class FailingAdapter(BaseAdapter):
        name = "failing_adapter"

        async def lookup(self, metadata: PhoneMetadata) -> AdapterResult:
            raise RuntimeError("Simulated network crash")

    meta = extract_metadata("+91 98100 00000")
    results = asyncio.run(
        run_all_adapters(meta, adapters=[PublicDorkAdapter(), FailingAdapter()])
    )

    assert len(results) == 2
    by_name = {r.adapter_name: r for r in results}
    assert by_name["public_dork_generator"].success is True
    assert by_name["failing_adapter"].success is False
    assert "Simulated network crash" in (by_name["failing_adapter"].error or "")