from __future__ import annotations

import asyncio
import json
import os
import re
import tomllib
import uuid
from collections import Counter
from pathlib import Path

from google.adk import Agent, Workflow
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

APP_NAME = "product_war_room"
MODEL_ID = "gemini-3.5-flash-lite"
REPORT_KEYS = (
    "evidence_report",
    "strategy_report",
    "critique_report",
    "final_memo",
)

DEMO_FEEDBACK = """GOAL: Choose one feature for a student productivity app.
R1 | I lose track of deadlines across different classes.
R2 | Notifications arrive too late to change my plan.
R3 | I want one weekly view instead of five separate pages.
R4 | Automatic planning feels risky unless I can edit it.
R5 | I spend Sunday night copying deadlines into my calendar.
R6 | I need to know which task is urgent, not see every task at once.
R7 | Group-project dates change and my personal plan becomes outdated.
R8 | I would trust suggestions more if the app explained why they were made."""

STOPWORDS = {
    "about",
    "after",
    "again",
    "because",
    "before",
    "being",
    "class",
    "classes",
    "could",
    "different",
    "every",
    "from",
    "have",
    "into",
    "more",
    "need",
    "separate",
    "should",
    "that",
    "their",
    "them",
    "they",
    "this",
    "want",
    "with",
    "would",
}


def configure_local_key() -> None:
    """Load GOOGLE_API_KEY from the local Streamlit secret file when available."""
    if os.getenv("GOOGLE_API_KEY"):
        return

    secret_path = Path(".streamlit/secrets.toml")
    if not secret_path.exists():
        return

    secrets = tomllib.loads(secret_path.read_text(encoding="utf-8"))
    api_key = secrets.get("GOOGLE_API_KEY")
    if api_key:
        os.environ["GOOGLE_API_KEY"] = str(api_key)


def retrieve_evidence(node_input: str) -> str:
    """Retrieve the most representative review lines from an ID-tagged corpus."""
    goal_match = re.search(r"(?m)^GOAL:\s*(.+)$", node_input)
    reviews = re.findall(r"(?m)^(R\d+)\s*\|\s*(.+)$", node_input)

    if not reviews:
        return (
            "STATUS: insufficient_evidence\n"
            "No review lines matched the required format `R# | feedback`."
        )

    document_frequency: Counter[str] = Counter()
    token_sets: dict[str, set[str]] = {}

    for review_id, review_text in reviews:
        tokens = {
            token
            for token in re.findall(r"[a-zA-Z]{3,}", review_text.lower())
            if token not in STOPWORDS
        }
        token_sets[review_id] = tokens
        document_frequency.update(tokens)

    ranked_reviews = sorted(
        reviews,
        key=lambda item: (
            sum(document_frequency[token] for token in token_sets[item[0]]),
            len(item[1]),
        ),
        reverse=True,
    )
    selected = ranked_reviews[:6]
    goal = goal_match.group(1).strip() if goal_match else "Choose one feature."
    evidence_lines = "\n".join(
        f"- [{review_id}] {review_text}" for review_id, review_text in selected
    )

    return (
        f"GOAL: {goal}\n"
        "RETRIEVAL METHOD: local lexical document-frequency ranking\n"
        f"AVAILABLE SOURCE IDS: {', '.join(review_id for review_id, _ in reviews)}\n"
        "RETRIEVED EVIDENCE:\n"
        f"{evidence_lines}\n"
        "GROUNDING RULE: Cite only the IDs and quotes shown above."
    )


def calculate_priority_score(
    reach: float,
    impact: float,
    confidence: float,
    effort: float,
) -> dict:
    """Calculate a comparable product priority score.

    Args:
        reach: Relative reach from 1 to 10.
        impact: Relative user impact from 1 to 10.
        confidence: Confidence percentage from 10 to 100.
        effort: Relative delivery effort from 1 to 10.

    Returns:
        A dictionary containing status and the calculated score.
    """
    numeric_inputs = {
        "reach": reach,
        "impact": impact,
        "confidence": confidence,
        "effort": effort,
    }
    for name, value in numeric_inputs.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return {"status": "error", "error_message": f"{name.title()} must be numeric."}

    ranges = {
        "Reach": (reach, 1, 10),
        "Impact": (impact, 1, 10),
        "Confidence": (confidence, 10, 100),
        "Effort": (effort, 1, 10),
    }
    for name, (value, minimum, maximum) in ranges.items():
        if not minimum <= value <= maximum:
            return {
                "status": "error",
                "error_message": f"{name} must be between {minimum} and {maximum}.",
            }

    score = round((reach * impact * (confidence / 100)) / effort, 2)
    return {
        "status": "success",
        "score": score,
        "formula": "reach * impact * (confidence / 100) / effort",
    }
async def pause_after_scout(node_input: str) -> str:
    print("Pausing for 12 seconds after Scout...")
    await asyncio.sleep(12)
    return node_input

async def pause_after_strategist(node_input: str) -> str:
    print("Pausing for 12 seconds after Strategist...")
    await asyncio.sleep(12)
    return node_input

async def pause_after_advocate(node_input: str) -> str:
    print("Pausing for 12 seconds after Devil's Advocate...")
    await asyncio.sleep(12)
    return node_input

evidence_scout = Agent(
    name="evidence_scout",
    model=MODEL_ID,
    description="Turns retrieved customer evidence into a cited problem brief.",
    instruction="""
You are the Evidence Scout in a product decision war room.
Use only the retrieved evidence in your node input.
Return a compact markdown report with these sections:
1. Repeated pain points
2. Conflicting needs
3. Strongest evidence quotes
4. Evidence gaps
Cite every factual bullet with one or more source IDs such as [R2].
Do not invent users, percentages, market facts, or source IDs.
If the evidence is insufficient, say so clearly.
""",
    output_key="evidence_report",
)

product_strategist = Agent(
    name="product_strategist",
    model=MODEL_ID,
    description="Creates and scores three product options from the evidence brief.",
    instruction="""
You are the Product Strategist. Your node input is the Evidence Scout report.
Create exactly three candidate features grounded in that report.
You MUST call calculate_priority_score exactly once for each candidate.
For each call, choose reach 1-10, impact 1-10, confidence 10-100, and effort 1-10.
Return markdown with:
- Evidence carried forward, including exact short quotes and their [R#] IDs
- A table with feature, reach, impact, confidence, effort, tool score, and citations
- A provisional winner and why
Do not add market facts or source IDs that are absent from the input.
""",
    tools=[calculate_priority_score],
    output_key="strategy_report",
)

devils_advocate = Agent(
    name="devils_advocate",
    model=MODEL_ID,
    description="Challenges unsupported product assumptions before a decision is made.",
    instruction="""
You are the Devil's Advocate. Audit the strategy report in your node input.
Check whether each proposal is supported by the carried-forward quotes and citations.
Identify conflicts, weak assumptions, delivery risks, and false precision in the scores.
Then produce a revised recommendation that preserves the useful evidence, citations,
and numerical score while removing unsupported claims.
Return markdown with:
1. Claims that survive scrutiny
2. Claims to reject or qualify
3. Strongest counterargument
4. Revised recommendation with citations
Never create a new source ID.
""",
    output_key="critique_report",
)

product_lead = Agent(
    name="product_lead",
    model=MODEL_ID,
    description="Converts the audited debate into one decision memo for human approval.",
    instruction="""
You are the Product Lead. Your node input is the Devil's Advocate audit and revised recommendation.
Create a concise markdown decision memo with these sections:
# Product Decision
## Selected feature
## Why this problem now
## Evidence
## Priority score and assumptions
## Risks and mitigations
## Rejected alternative
## Human approval checklist
Select exactly one feature. Preserve valid [R#] citations and the audited numerical score.
Do not add facts, quotes, or source IDs that are not present in the input.
End with: Status: Awaiting human approval.
""",
    output_key="final_memo",
)

root_agent = Workflow(
    name="product_war_room",
    edges=[
        (
            "START",
            retrieve_evidence,
            evidence_scout,
            pause_after_scout,
            product_strategist,
            pause_after_strategist,
            devils_advocate,
            pause_after_advocate,
            product_lead,
        )
    ],
)

async def run_war_room(feedback: str) -> dict[str, str]:
    """Run a fresh Product War Room session and return all saved agent reports."""
    configure_local_key()
    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError("GOOGLE_API_KEY is not configured.")

    user_id = "portfolio_user"
    session_id = uuid.uuid4().hex
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session_id,
    )
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )
    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=feedback)],
    )

    async for _event in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=message,
    ):
        pass

    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session_id,
    )
    if session is None:
        raise RuntimeError("The agent session could not be loaded.")

    return {key: str(session.state.get(key, "")) for key in REPORT_KEYS}


if __name__ == "__main__":
    reports = asyncio.run(run_war_room(DEMO_FEEDBACK))
    print(json.dumps(reports, indent=2))