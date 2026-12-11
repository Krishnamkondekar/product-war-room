# Product War Room

Product War Room is a public multi-agent product strategy demo. It retrieves representative customer evidence, runs four specialist AI roles, calculates comparable feature scores through a deterministic tool, audits weak assumptions, and asks a human to approve the final decision.

<<<<<<< HEAD
Live demo: https://war-room-manager.streamlit.app/
=======
Live demo: `https://war-room-manager.streamlit.app/` 
>>>>>>> 26eae4c3270a0e9399f7b239376588f131419052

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
![Desktop screenshot of a dark Product War Room results interface labeled 4 Agent stages, 6 Valid citations, and 100 percent Grounding score. The top navigation is Evidence Scout, Product Strategist, Devil's Advocate, and Product Lead. The Devil's Advocate section presents Claims that Survive Scrutiny and Claims to Reject or Qualify, including contradictory feedback about calendar automation, reminder frequency, and time horizons. A strongest counterargument warns that an optional auto-planning and manual-control toggle would mask rather than solve underlying architectural problems. The interface sits in a wide desktop window on a dark navy background and conveys a technical, analytical tone.](result.png)