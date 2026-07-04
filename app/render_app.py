"""Simplified FastAPI entry point for Render deployment.

Strips out all GCP-specific dependencies (google.auth, Cloud Logging,
telemetry, A2A, reasoning engine) so the agent can run on any platform
with just a GOOGLE_API_KEY environment variable.
"""

import os

from dotenv import load_dotenv
from google.adk.cli.fast_api import get_fast_api_app

load_dotenv()

# Ensure we're using Gemini API key auth, not Vertex AI
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "False")

AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = get_fast_api_app(
    agents_dir=AGENT_DIR,
    web=True,
    allow_origins=["*"],
)
app.title = "disaster-navigator"
app.description = "Disaster Navigator — ADK Multi-Agent System"

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
