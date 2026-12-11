# Product War Room

Product War Room is a public multi-agent product strategy demo. It retrieves representative customer evidence, runs four specialist AI roles, calculates comparable feature scores through a deterministic tool, audits weak assumptions, and asks a human to approve the final decision.

Live demo: Add the `https://war-room-manager.streamlit.app/` after deployment.

## Architecture

`Customer feedback -> lexical retrieval -> Evidence Scout -> Product Strategist + scoring tool -> Devil's Advocate -> Product Lead -> grounding evaluator -> human approval`

## What this demonstrates

- Google ADK graph-based workflow orchestration
- Retrieval-augmented generation with traceable source IDs
- Custom function calling for deterministic product scoring
- Generator-critic decision design
- Automated citation evaluation
- Human-in-the-loop approval
- Streamlit Community Cloud deployment and secret management

## Run on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:

```toml
GOOGLE_API_KEY = "your-api-key-here"
```

Run the app:

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

## Privacy

Use synthetic or non-confidential feedback. The selected Gemini free tier may use submitted content to improve Google's products.
