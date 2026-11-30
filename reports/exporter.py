import io
import json
from datetime import datetime, timezone
from typing import List
import pandas as pd
from fpdf import FPDF


def export_json_bytes(result: dict) -> bytes:
    return json.dumps(result, indent=2).encode("utf-8")


def export_csv_bytes(results: List[dict]) -> bytes:
    rows = []
    for res in results:
        meta = res["metadata"]
        parsed = meta["parsed"]
        risk = res["risk"]
        rows.append(
            {
                "raw_input": parsed["raw_input"],
                "e164": parsed["e164"],
                "is_valid": parsed["is_valid"],
                "region_code": parsed["region_code"],
                "line_type": meta["line_type"],
                "original_carrier": meta["original_carrier"],
                "region_description": meta["region_description"],
                "risk_score": risk["score"],
                "risk_level": risk["level"],
                "cache_hit": res.get("cache_hit", False),
            }
        )
    df = pd.DataFrame(rows)
    return df.to_csv(index=False).encode("utf-8")


def export_pdf_bytes(result: dict, purpose: str) -> bytes:
    meta = result["metadata"]
    parsed = meta["parsed"]
    risk = result["risk"]

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Header
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Legal OSINT Phone Metadata Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 10)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    pdf.cell(0, 6, f"Generated: {timestamp}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 6, f"Stated Purpose: {purpose}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Core Metadata
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Target Metadata", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    fields = [
        ("Raw Input", parsed["raw_input"]),
        ("E.164 Normalized", parsed["e164"] or "N/A"),
        ("Valid Structure", str(parsed["is_valid"])),
        ("Line Type", meta["line_type"]),
        ("Original Carrier", meta["original_carrier"] or "Unknown"),
        ("Region / Circle", meta["region_description"] or "Unknown"),
        ("Timezones", ", ".join(meta["timezones"]) or "Unknown"),
    ]
    for label, value in fields:
        pdf.cell(0, 6, f"{label}: {value}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Risk Assessment
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Risk Assessment", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(
        0,
        6,
        f"Score: {risk['score']}/100  |  Level: {risk['level']}",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    if risk["factors"]:
        for factor in risk["factors"]:
            pdf.multi_cell(0, 6, f"- [{factor['points']} pts] {factor['rule']}: {factor['reason']}")
    else:
        pdf.cell(0, 6, "- No elevated risk factors detected.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Caveat
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(
        0,
        5,
        "Disclaimer: Passive, public OSINT metadata only. Carrier reflects original allocation "
        "and does not account for Mobile Number Portability (MNP).",
    )

    buffer = io.BytesIO()
    pdf.output(buffer)
    return buffer.getvalue()