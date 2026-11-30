import asyncio
import pandas as pd
import streamlit as st

from core.pipeline import analyze_number
from db.audit import AuditLogger
from reports.exporter import export_csv_bytes, export_json_bytes, export_pdf_bytes

st.set_page_config(
    page_title="Legal OSINT Phone Analyzer",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 Legal OSINT Footprint & Phone Metadata Analyzer")
st.caption("Passive, privacy-compliant phone intelligence, risk scoring, and reporting.")

# Sidebar: Ethical Use Gate & Settings
with st.sidebar:
    st.header("Compliance & Settings")
    authorized = st.checkbox(
        "I confirm I have lawful authorization to investigate these targets.",
        value=False,
    )
    purpose = st.text_input("Investigation Purpose", value="Authorized SOC triage")
    default_region = st.selectbox("Default Region", ["IN", "US", "GB", "AE", "DE"], index=0)
    use_cache = st.checkbox("Use 24h SQLite Cache", value=True)
    st.divider()
    st.info(
        "This tool uses strictly passive, public OSINT data. It does not query "
        "private telecom SDR/CDR records or leaked PII databases."
    )

tab_single, tab_batch, tab_audit = st.tabs(
    ["Single Lookup", "Batch Triage (CSV/TXT)", "Audit Trail"]
)

# --- TAB 1: Single Lookup ---
with tab_single:
    phone_input = st.text_input(
        "Enter Phone Number (e.g., +91 98100 00000)",
        placeholder="+91 98100 00000",
    )

    if st.button("Run Analysis", type="primary", disabled=not authorized):
        if not phone_input.strip():
            st.warning("Please enter a phone number.")
        else:
            with st.spinner("Running offline metadata & async OSINT adapters..."):
                result = asyncio.run(
                    analyze_number(
                        phone_input,
                        purpose=purpose,
                        default_region=default_region,
                        use_cache=use_cache,
                    )
                )

            meta = result["metadata"]
            parsed = meta["parsed"]
            risk = result["risk"]

            # Top KPI cards
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("E.164 Normalized", parsed["e164"] or "Invalid")
            c2.metric("Line Type", meta["line_type"])
            c3.metric("Original Carrier", meta["original_carrier"] or "Unknown")
            c4.metric("Risk Score", f"{risk['score']}/100 ({risk['level']})")

            if result.get("cache_hit"):
                st.caption("⚡ Served from 24-hour SQLite cache.")

            st.caption(f"ℹ️ {meta['mnp_caveat']}")

            # Risk Breakdown
            st.subheader("Explainable Risk Breakdown")
            if risk["factors"]:
                st.dataframe(pd.DataFrame(risk["factors"]), use_container_width=True)
            else:
                st.success("No elevated risk signals detected.")

            # OSINT Evidence & Clickable Dorks
            st.subheader("Public OSINT Footprint & Adapters")
            for adapter in result["adapters"]:
                with st.expander(f"Adapter: {adapter['adapter_name']}", expanded=True):
                    if not adapter["success"]:
                        st.error(adapter["error"])
                    for item in adapter["evidence"]:
                        if item["url"]:
                            st.markdown(f"- **{item['category']}**: [{item['signal']}]({item['url']})")
                        else:
                            st.markdown(f"- **{item['category']}**: {item['signal']}")

            # Export Buttons
            st.subheader("Export Case Report")
            e1, e2, e3 = st.columns(3)
            e1.download_button(
                "Download JSON",
                data=export_json_bytes(result),
                file_name="osint_report.json",
                mime="application/json",
            )
            e2.download_button(
                "Download CSV",
                data=export_csv_bytes([result]),
                file_name="osint_report.csv",
                mime="text/csv",
            )
            e3.download_button(
                "Download PDF",
                data=export_pdf_bytes(result, purpose=purpose),
                file_name="osint_report.pdf",
                mime="application/pdf",
            )

# --- TAB 2: Batch Triage ---
with tab_batch:
    uploaded = st.file_uploader("Upload a .txt or .csv file (one number per line)", type=["txt", "csv"])
    if uploaded and st.button("Run Batch Analysis", type="primary", disabled=not authorized):
        lines = [
            line.strip().split(",")[0]
            for line in uploaded.getvalue().decode("utf-8").splitlines()
            if line.strip()
        ]
        results = []
        progress = st.progress(0)
        for idx, num in enumerate(lines):
            res = asyncio.run(
                analyze_number(num, purpose=purpose, default_region=default_region, use_cache=use_cache)
            )
            results.append(res)
            progress.progress((idx + 1) / len(lines))

        csv_bytes = export_csv_bytes(results)
        st.dataframe(pd.read_csv(pd.io.common.BytesIO(csv_bytes)), use_container_width=True)
        st.download_button(
            "Download Batch CSV",
            data=csv_bytes,
            file_name="batch_osint_report.csv",
            mime="text/csv",
        )

# --- TAB 3: Audit Trail ---
with tab_audit:
    st.subheader("Recent Privacy-Safe Audit Logs")
    logs = AuditLogger().recent_logs(limit=25)
    if logs:
        st.dataframe(pd.DataFrame(logs), use_container_width=True)
    else:
        st.info("No audit records yet.")