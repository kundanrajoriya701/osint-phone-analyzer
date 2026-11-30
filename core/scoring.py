from pathlib import Path
from typing import List
import yaml
from pydantic import BaseModel

from adapters.base import AdapterResult
from core.metadata import PhoneMetadata

DEFAULT_WEIGHTS_PATH = Path(__file__).resolve().parent.parent / "config" / "weights.yaml"


class ScoreFactor(BaseModel):
    rule: str
    points: int
    reason: str


class RiskAssessment(BaseModel):
    score: int
    level: str  # LOW | MEDIUM | HIGH
    factors: List[ScoreFactor] = []


def load_scoring_config(config_path: Path = DEFAULT_WEIGHTS_PATH) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def calculate_risk_score(
    metadata: PhoneMetadata,
    adapter_results: List[AdapterResult],
    config_path: Path = DEFAULT_WEIGHTS_PATH,
) -> RiskAssessment:
    """Compute an explainable 0-100 risk score from metadata and OSINT evidence."""
    config = load_scoring_config(config_path)
    weights = config["weights"]
    thresholds = config["thresholds"]

    factors: List[ScoreFactor] = []

    if not metadata.parsed.is_valid:
        factors.append(
            ScoreFactor(
                rule="invalid_number",
                points=weights["invalid_number"],
                reason="Number failed structural E.164 validation.",
            )
        )

    if metadata.line_type == "VOIP":
        factors.append(
            ScoreFactor(
                rule="voip_line",
                points=weights["voip_line"],
                reason="VoIP numbers carry higher disposable/burner risk.",
            )
        )
    elif metadata.line_type == "PREMIUM_RATE":
        factors.append(
            ScoreFactor(
                rule="premium_rate",
                points=weights["premium_rate"],
                reason="Premium-rate number classification.",
            )
        )

    if metadata.parsed.is_valid and not metadata.original_carrier:
        factors.append(
            ScoreFactor(
                rule="missing_carrier",
                points=weights["missing_carrier"],
                reason="No original telecom carrier allocation found.",
            )
        )

    for result in adapter_results:
        for item in result.evidence:
            if item.category == "api_validation":
                factors.append(
                    ScoreFactor(
                        rule="api_flagged_inactive",
                        points=weights["api_flagged_inactive"],
                        reason=item.signal,
                    )
                )

    total_score = min(sum(f.points for f in factors), 100)

    if total_score >= thresholds["high"]:
        level = "HIGH"
    elif total_score >= thresholds["medium"]:
        level = "MEDIUM"
    else:
        level = "LOW"

    return RiskAssessment(score=total_score, level=level, factors=factors)