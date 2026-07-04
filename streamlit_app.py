"""Streamlit Cloud frontend for Disaster Navigator ADK Agent."""

import asyncio
import os

import streamlit as st

# Set env vars from Streamlit secrets before any ADK imports
if "GOOGLE_API_KEY" in st.secrets:
    os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]
if "GEMINI_MODEL" in st.secrets:
    os.environ["GEMINI_MODEL"] = st.secrets["GEMINI_MODEL"]
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "False")
os.environ.setdefault("GEMINI_MODEL", "gemini-2.5-flash")

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import root_agent, app as adk_app

# --- Page Config ---
st.set_page_config(
    page_title="Disaster Navigator",
    page_icon="🌍",
    layout="centered",
)

st.title("🌍 Disaster Navigator")
st.caption("AI-powered multi-agent disaster response system")

# --- Session State ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_service" not in st.session_state:
    st.session_state.session_service = InMemorySessionService()
if "session_id" not in st.session_state:
    st.session_state.session_id = "streamlit-session-001"
if "user_id" not in st.session_state:
    st.session_state.user_id = "streamlit-user"


async def run_agent(user_input: str) -> str:
    """Run the ADK agent and collect the response."""
    runner = Runner(
        app=adk_app,
        session_service=st.session_state.session_service,
        auto_create_session=True,
    )

    response_parts = []
    async for event in runner.run_async(
        user_id=st.session_state.user_id,
        session_id=st.session_state.session_id,
        new_message=types.Content(
            role="user", parts=[types.Part.from_text(text=user_input)]
        ),
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    response_parts.append(part.text)

    return "\n".join(response_parts) if response_parts else "No response from agent."


# --- Chat History ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- User Input ---
if prompt := st.chat_input("Describe your emergency or ask for help..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("🔍 Analyzing threat & coordinating agents..."):
            try:
                response = asyncio.run(run_agent(prompt))
            except RuntimeError:
                # If event loop already running (Streamlit uses asyncio internally)
                loop = asyncio.get_event_loop()
                response = loop.run_until_complete(run_agent(prompt))
            st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})

# --- Sidebar ---
with st.sidebar:
    st.header("ℹ️ About")
    st.markdown(
        """
        **Disaster Navigator** uses Google ADK multi-agent
        workflow to coordinate disaster response:

        - 🔎 **Threat Analyzer** — alerts & severity
        - 🗺️ **Navigation Advisor** — safe zones & routes
        - 📡 **Comm Assistant** — emergency messages
        - 🛡️ **Security Checkpoint** — PII & injection guard

        Built with Google ADK 2.0 + MCP Server
        """
    )
    st.divider()
    st.markdown("**Sample queries:**")
    st.code("There's a wildfire near LA, I'm at 34.05, -118.24")
    st.code("Earthquake in Tokyo, find nearest shelters")
    st.code("Draft emergency SMS for my family about flooding")
