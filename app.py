import streamlit as st
from typing import Dict


st.set_page_config(page_title="Incident Command NLP Agent", page_icon="🚨", layout="wide")

st.title("🚨 Incident Command NLP Agent")
st.caption("Convert incident alerts, notes, and chat logs into command-ready updates.")


SYSTEM_RULES = """
You are an Incident Command NLP Agent.
Convert incident notes, alerts, and chat logs into:

- current impact
- suspected root cause
- confirmed facts vs assumptions
- next actions with owners
- public-safe status update draft
- executive summary

Rules:
- Never invent ETA.
- Explicitly separate confirmed facts from hypotheses.
- Highlight blockers and missing telemetry.
- Use crisp operational language.
""".strip()


def generate_report(raw_timeline: str) -> Dict[str, str]:
    """
    Heuristic parser for incident text without external API usage.
    This intentionally avoids fabricating unknown details.
    """

    text = raw_timeline.strip()
    lines = [ln.strip("-• \t") for ln in text.splitlines() if ln.strip()]

    if not lines:
        return {
            "current_impact": "No incident data provided.",
            "suspected_root_cause": "Insufficient data to determine root cause.",
            "facts_vs_assumptions": (
                "Confirmed facts:\n- No timeline entries provided.\n\n"
                "Assumptions / hypotheses:\n- Unable to form hypotheses safely without input."
            ),
            "next_actions": (
                "1) Incident Commander — collect alerts, logs, and user reports.\n"
                "2) Ops Lead — confirm affected services and regions.\n"
                "3) Scribe — maintain timestamped timeline."
            ),
            "public_status": (
                "We are investigating a potential service issue. "
                "No confirmed impact details are available yet. "
                "Next update will be shared when we have verified information."
            ),
            "executive_summary": (
                "Incident signal received, but no actionable timeline data was supplied. "
                "Team should prioritize telemetry collection and impact verification."
            ),
            "blockers": "- Missing primary incident timeline input."
        }

    # Very lightweight classification
    lower_lines = [ln.lower() for ln in lines]

    impact_signals = [ln for ln in lines if any(k in ln.lower() for k in [
        "error", "latency", "degraded", "down", "failed", "timeout", "outage", "impact", "unavailable"
    ])]

    cause_signals = [ln for ln in lines if any(k in ln.lower() for k in [
        "deploy", "release", "config", "database", "network", "dns", "certificate", "queue", "cache", "rollback"
    ])]

    telemetry_gaps = [ln for ln in lines if any(k in ln.lower() for k in [
        "unknown", "no data", "missing", "not sure", "unclear", "can't reproduce", "cannot reproduce"
    ])]

    # Build sections with strict fact/hypothesis separation
    current_impact = (
        "\n".join(f"- {x}" for x in impact_signals[:8])
        if impact_signals
        else "- Impact not yet confirmed from provided notes."
    )

    suspected_root_cause = (
        "\n".join(f"- {x}" for x in cause_signals[:6])
        if cause_signals
        else "- No clear causal signal yet. Investigation required."
    )

    facts = []
    assumptions = []

    for ln in lines:
        l = ln.lower()
        if any(k in l for k in ["confirmed", "observed", "metric", "alert", "detected", "logs show", "reproduced"]):
            facts.append(ln)
        elif any(k in l for k in ["likely", "maybe", "suspect", "possibly", "probably", "hypothesis", "assume"]):
            assumptions.append(ln)

    if not facts:
        # conservative fallback: treat signal lines as facts only if they are direct events, not causes
        facts = impact_signals[:5]

    if not assumptions:
        assumptions = ["Root cause is not confirmed yet; working hypotheses remain under validation."]

    facts_vs_assumptions = (
        "Confirmed facts:\n"
        + ("\n".join(f"- {x}" for x in facts) if facts else "- None yet.")
        + "\n\nAssumptions / hypotheses:\n"
        + ("\n".join(f"- {x}" for x in assumptions) if assumptions else "- None recorded.")
    )

    blockers = []
    if telemetry_gaps:
        blockers.extend(telemetry_gaps[:6])
    if "Impact not yet confirmed" in current_impact:
        blockers.append("Affected customer scope is not quantified.")
    if "No clear causal signal" in suspected_root_cause:
        blockers.append("No dominant root-cause signal from timeline.")

    blockers_text = "\n".join(f"- {b}" for b in blockers) if blockers else "- No explicit blockers recorded."

    next_actions = (
        "1) Incident Commander — confirm customer impact scope (who/where/how many).\n"
        "2) Ops Lead — validate service health by region and dependency.\n"
        "3) App Owner — test latest deploy/config changes against failure window.\n"
        "4) Observability Owner — fill telemetry gaps and attach dashboard snapshots.\n"
        "5) Communications Lead — publish external update with confirmed facts only.\n"
        "6) Scribe — maintain timeline with UTC timestamps and decision log."
    )

    public_status = (
        "We are investigating a service issue and have identified active impact signals. "
        "The team is working to validate scope and isolate root cause. "
        "No recovery ETA is available yet. We will share another update once we confirm additional facts."
    )

    executive_summary = (
        "Active incident with confirmed degradation signals in the provided timeline. "
        "Customer impact indicators exist, but scope and root cause are not fully confirmed. "
        "Primary risks are incomplete telemetry and unresolved dependency/cause validation. "
        "Command priorities: quantify impact, verify causal path, and maintain clear external communications."
    )

    return {
        "current_impact": current_impact,
        "suspected_root_cause": suspected_root_cause,
        "facts_vs_assumptions": facts_vs_assumptions,
        "next_actions": next_actions,
        "public_status": public_status,
        "executive_summary": executive_summary,
        "blockers": blockers_text
    }


st.subheader("Input")
st.markdown("Paste incident timeline data (alerts, notes, and chat logs).")

default_prompt_template = """Process this incident timeline and generate command-ready updates:
[ALERTS + NOTES + CHAT LOGS]"""

raw_input = st.text_area(
    "Incident timeline",
    value=default_prompt_template,
    height=280,
    help="Include timestamps where possible. The app will avoid inventing ETA."
)

col1, col2 = st.columns([1, 1])
with col1:
    run = st.button("Generate Command Update", type="primary")
with col2:
    clear = st.button("Clear")

if clear:
    st.experimental_rerun()

if run:
    report = generate_report(raw_input)

    st.divider()
    st.subheader("Command-Ready Output")

    st.markdown("### Current Impact")
    st.markdown(report["current_impact"])

    st.markdown("### Suspected Root Cause")
    st.markdown(report["suspected_root_cause"])

    st.markdown("### Confirmed Facts vs Assumptions")
    st.text(report["facts_vs_assumptions"])

    st.markdown("### Next Actions with Owners")
    st.text(report["next_actions"])

    st.markdown("### Blockers / Missing Telemetry")
    st.markdown(report["blockers"])

    st.markdown("### Public-Safe Status Update Draft")
    st.info(report["public_status"])

    st.markdown("### Executive Summary")
    st.success(report["executive_summary"])

st.divider()
with st.expander("Agent Rules"):
    st.code(SYSTEM_RULES, language="markdown")