from adapters.base import AdapterResult, EvidenceItem
from core.metadata import PhoneMetadata, extract_metadata
from core.scoring import calculate_risk_score
from db.audit import AuditLogger, redact_number
from db.cache import LookupCache


def test_risk_score_valid_mobile_is_low():
    meta = extract_metadata("+91 98100 00000")
    assessment = calculate_risk_score(meta, [])

    assert assessment.score == 0
    assert assessment.level == "LOW"
    assert assessment.factors == []


def test_risk_score_invalid_number_is_medium():
    meta = extract_metadata("12345")
    assessment = calculate_risk_score(meta, [])

    assert assessment.score == 40
    assert assessment.level == "MEDIUM"
    assert any(f.rule == "invalid_number" for f in assessment.factors)


def test_risk_score_voip_and_api_flag_is_high():
    meta = extract_metadata("+91 98100 00000")
    voip_meta = PhoneMetadata(
        **{**meta.model_dump(), "line_type": "VOIP", "original_carrier": None}
    )
    flagged_adapter = AdapterResult(
        adapter_name="reputation_check",
        success=True,
        evidence=[
            EvidenceItem(
                source="reputation_check",
                category="api_validation",
                signal="External reputation API flagged number as inactive/invalid.",
                confidence="medium",
            )
        ],
    )

    assessment = calculate_risk_score(voip_meta, [flagged_adapter])

    # 30 (voip_line) + 10 (missing_carrier) + 25 (api_flagged_inactive) = 65
    assert assessment.score == 65
    assert assessment.level == "HIGH"
    rules = {f.rule for f in assessment.factors}
    assert rules == {"voip_line", "missing_carrier", "api_flagged_inactive"}


def test_lookup_cache_set_and_get(tmp_path):
    cache = LookupCache(db_path=tmp_path / "test_cache.db", ttl_seconds=60)
    payload = {"risk": {"score": 10, "level": "LOW"}}

    cache.set("+919810000000", payload)
    assert cache.get("+919810000000") == payload
    assert cache.get("+910000000000") is None


def test_lookup_cache_ttl_expiration(tmp_path, monkeypatch):
    current_time = [1000.0]
    monkeypatch.setattr("db.cache.time.time", lambda: current_time[0])

    cache = LookupCache(db_path=tmp_path / "test_ttl.db", ttl_seconds=60)
    cache.set("+919810000000", {"status": "fresh"})

    # Still valid at +30 seconds
    current_time[0] = 1030.0
    assert cache.get("+919810000000") == {"status": "fresh"}

    # Expired at +61 seconds
    current_time[0] = 1061.0
    assert cache.get("+919810000000") is None


def test_redact_number():
    assert redact_number("+919810000000") == "+91******0000"
    assert redact_number("12345") == "***"


def test_audit_logger_records_redacted_entry(tmp_path):
    audit = AuditLogger(db_path=tmp_path / "test_audit.db")
    audit.log_query(
        target_e164="+919810000000",
        risk_score=30,
        risk_level="MEDIUM",
        purpose="Unit test verification",
        cache_hit=True,
    )

    logs = audit.recent_logs(limit=5)
    assert len(logs) == 1
    assert logs[0]["redacted_target"] == "+91******0000"
    assert logs[0]["risk_score"] == 30
    assert logs[0]["risk_level"] == "MEDIUM"
    assert logs[0]["purpose"] == "Unit test verification"
    assert logs[0]["cache_hit"] == 1