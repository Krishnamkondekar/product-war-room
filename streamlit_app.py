import asyncio
import os
import re

import streamlit as st

try:
    os.environ["GOOGLE_API_KEY"] = str(st.secrets["GOOGLE_API_KEY"])
except Exception:
    pass

from war_room import DEMO_FEEDBACK, run_war_room


def evaluate_grounding(feedback: str, final_memo: str) -> tuple[int, int, set[str]]:
    """Score citation validity and minimum evidence coverage."""
    source_ids = set(re.findall(r"(?m)^(R\d+)\s*\|", feedback))
    cited_ids = set(re.findall(r"\bR\d+\b", final_memo))
    invalid_ids = cited_ids - source_ids
    valid_ids = cited_ids & source_ids

    if not cited_ids:
        return 0, 0, invalid_ids

    precision = len(valid_ids) / len(cited_ids)
    coverage = min(len(valid_ids) / 3, 1.0)
    score = round((0.7 * precision + 0.3 * coverage) * 100)
    return score, len(valid_ids), invalid_ids


st.set_page_config(
    page_title="Product War Room",
    layout="wide",
)

if "outputs" not in st.session_state:
    st.session_state["outputs"] = None
if "decision" not in st.session_state:
    st.session_state["decision"] = "Awaiting human approval"

st.markdown("# Product War Room")
st.markdown(
    "Four AI specialists turn customer feedback into one evidence-grounded "
    "product decision, then hand control back to a human."
)
st.markdown(
    ":orange[Privacy note:] Use synthetic or non-confidential feedback. "
    "Free-tier Gemini requests may be used to improve Google's products."
)

feedback = st.text_area(
    "Customer feedback corpus",
    value=DEMO_FEEDBACK,
    height=300,
    help="Keep one review per line in the format R# | feedback.",
)

if st.button("Run War Room", type="primary", width="stretch"):
    if not os.getenv("GOOGLE_API_KEY"):
        st.error(
            "GOOGLE_API_KEY is missing. Add it to .streamlit/secrets.toml "
            "or Community Cloud secrets."
        )
    else:
        try:
            with st.status(
                "Running retrieval and the four-stage agent debate...",
                expanded=True,
            ) as run_status:
                st.markdown("Retrieving representative evidence and source IDs.")
                outputs = asyncio.run(run_war_room(feedback))
                st.markdown("Scoring ideas, challenging assumptions, and drafting the memo.")
                run_status.update(
                    label="War Room complete",
                    state="complete",
                    expanded=False,
                )
            st.session_state["outputs"] = outputs
            st.session_state["decision"] = "Awaiting human approval"
        except Exception as exc:
            st.error(f"Workflow failed: {exc}")

outputs = st.session_state["outputs"]
if outputs:
    score, valid_count, invalid_ids = evaluate_grounding(
        feedback,
        outputs["final_memo"],
    )

    metric_a, metric_b, metric_c = st.columns(3, divider=True)
    metric_a.metric("Agent stages", "4", border=True)
    metric_b.metric("Valid citations", str(valid_count), border=True)
    metric_c.metric("Grounding score", f"{score}%", border=True)

    if invalid_ids:
        st.error(
            "Unsupported citation IDs detected: " + ", ".join(sorted(invalid_ids))
        )

    evidence_tab, strategy_tab, critique_tab, decision_tab = st.tabs(
        ["Evidence Scout", "Product Strategist", "Devil's Advocate", "Product Lead"]
    )
    with evidence_tab:
        st.markdown(outputs["evidence_report"])
    with strategy_tab:
        st.markdown(outputs["strategy_report"])
    with critique_tab:
        st.markdown(outputs["critique_report"])
    with decision_tab:
        st.markdown(outputs["final_memo"])

    approve_col, reject_col = st.columns(2)
    if approve_col.button(
        "Approve recommendation",
        type="primary",
        key="approve_decision",
        width="stretch",
    ):
        st.session_state["decision"] = "Approved for validation"
    if reject_col.button(
        "Reject and revise",
        key="reject_decision",
        width="stretch",
    ):
        st.session_state["decision"] = "Rejected pending stronger evidence"

    if st.session_state["decision"].startswith("Approved"):
        st.success(st.session_state["decision"])
    elif st.session_state["decision"].startswith("Rejected"):
        st.error(st.session_state["decision"])
    else:
        st.markdown(f"**Decision status:** {st.session_state['decision']}")

    st.download_button(
        "Download decision memo",
        data=outputs["final_memo"],
        file_name="product-war-room-decision.md",
        width="stretch",
    )