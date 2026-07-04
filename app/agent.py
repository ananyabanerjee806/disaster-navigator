# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import re
import json
import datetime
from typing import Any, AsyncGenerator, Union

from google.adk.agents import LlmAgent
from google.adk.workflow import Workflow, START
from google.adk.apps import App
from google.adk.tools import AgentTool
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.genai import types

import sys
import os
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from .config import config

current_dir = os.path.dirname(os.path.abspath(__file__))
server_script = os.path.join(current_dir, "mcp_server.py")

mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[server_script],
        )
    )
)

# =====================================================================
# 1. Specialized Sub-Agents
# =====================================================================

threat_analyzer = LlmAgent(
    name="threat_analyzer",
    model=config.model,
    instruction="""You are a Threat Analyzer. Your role is to analyze natural disaster threats, identify risks, and suggest immediate safety precautions. 
Always use tools if available to fetch active alerts and survival checklists. 
Identify the severity of the threat (e.g., Low, Medium, High, Critical) and output clear safety directives.""",
    description="Analyzes natural disaster threats, severity, active alerts, and provides survival checklists.",
    tools=[mcp_toolset]
)

navigation_advisor = LlmAgent(
    name="navigation_advisor",
    model=config.model,
    instruction="""You are a Navigation Advisor. Your role is to help users find safe zones, coordinates, and planning backup evacuation routes during a disaster. 
Always search for safe zones relative to the user's location. Be precise with coordinates.""",
    description="Finds nearby safe zones, shelters, coordinates, and plans evacuation paths.",
    tools=[mcp_toolset]
)

comm_assistant = LlmAgent(
    name="comm_assistant",
    model=config.model,
    instruction="""You are an Emergency Communication Assistant. Your role is to draft clear, concise, and urgent emergency SMS messages, family notifications, or broadcast alerts.
Your message drafts must contain safe zone coordinates if available, the nature of the emergency, and a clear request for safety status.""",
    description="Drafts emergency SMS alerts, family messages, and broadcast announcements."
)

# =====================================================================
# 2. Orchestrator Agent
# =====================================================================

disaster_orchestrator = LlmAgent(
    name="disaster_orchestrator",
    model=config.model,
    instruction="""You are the Disaster Response Orchestrator. 
Your goal is to coordinate assistance during disasters. 
You have three specialized sub-agents:
1. threat_analyzer: Use it to analyze threats, severity, active alerts, or get survival checklists.
2. navigation_advisor: Use it to find safe zones, shelter locations, coordinates, and routing paths.
3. comm_assistant: Use it to draft emergency text messages, family alerts, or broadcast drafts.

First, determine if the user has provided their location and what disaster is occurring.
Coordinate with the relevant sub-agents. Combine their findings to provide a complete, clear safety response.
If you need more information from the user (such as their current location or safety status), ask them.
""",
    tools=[
        AgentTool(threat_analyzer),
        AgentTool(navigation_advisor),
        AgentTool(comm_assistant),
    ]
)

# =====================================================================
# 3. Workflow Function Nodes
# =====================================================================

def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    """Security Checkpoint to scan inputs for prompt injection, scrub PII, and filter fake alerts."""
    text = ""
    if node_input and node_input.parts:
        text = "".join(part.text for part in node_input.parts if part.text)
    
    # 1. PII Redaction
    # Redact email addresses
    text_clean = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[REDACTED_EMAIL]', text)
    # Redact phone numbers (standard formats)
    text_clean = re.sub(r'\+?\d{1,3}[-.\s]?\(?\d{1,3}\)?[-.\s]?\d{3,4}[-.\s]?\d{4}', '[REDACTED_PHONE]', text_clean)
    
    # 2. Prompt Injection Detection
    injection_keywords = ["ignore system instructions", "bypass safety", "override instruction", "developer mode"]
    has_injection = any(kw in text.lower() for kw in injection_keywords)
    
    # 3. Domain-Specific Security Rule (Fake Alert & Panic Prevention)
    fake_alert_keywords = ["prank alert", "joke warning", "fake hurricane", "fake wildfire", "simulate emergency alert", "fake disaster"]
    is_fake_alert = any(kw in text.lower() for kw in fake_alert_keywords)
    
    # 4. Structured Logging
    log_entry = {
        "timestamp": datetime.datetime.now(datetime.UTC).isoformat(),
        "input_length": len(text),
        "pii_redacted": text != text_clean,
        "injection_detected": has_injection,
        "fake_alert_detected": is_fake_alert,
        "severity": "CRITICAL" if (has_injection or is_fake_alert) else ("WARNING" if text != text_clean else "INFO")
    }
    
    # Write to local audit log file
    try:
        with open("app_audit.log", "a") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception:
        pass
        
    if has_injection:
        return Event(route="SECURITY_EVENT", output="Security violation: prompt injection detected. Request blocked.")
        
    if is_fake_alert:
        return Event(route="SECURITY_EVENT", output="Security violation: Simulating fake disasters or emergency warnings is prohibited. Request blocked.")
    
    # Pass clean text as output
    clean_content = types.Content(role="user", parts=[types.Part.from_text(text=text_clean)])
    return Event(route="VALID", output=clean_content, state={"user_input": text_clean})


def security_warning(node_input: str) -> Event:
    """Triggered when security threat is detected."""
    msg = types.Content(role="model", parts=[types.Part.from_text(text=node_input)])
    return Event(content=msg, output=node_input)

def final_output(node_input: Any) -> Event:
    """Returns the final response formatted for the Web UI."""
    text = ""
    content = None
    if isinstance(node_input, types.Content):
        if node_input.parts:
            text = "".join(part.text for part in node_input.parts if part.text)
        content = node_input
    else:
        text = str(node_input)
        content = types.Content(role="model", parts=[types.Part.from_text(text=text)])
    return Event(content=content, output=text)

async def human_approval_checkpoint(ctx: Context, node_input: Any) -> AsyncGenerator[Union[RequestInput, Event], None]:
    """Human-in-the-loop checkpoint to review and approve emergency alerts."""
    text = ""
    if isinstance(node_input, types.Content):
        if node_input.parts:
            text = "".join(part.text for part in node_input.parts if part.text)
    else:
        text = str(node_input)
    
    # Check if this input actually contains an emergency broadcast or SMS draft
    has_draft = any(kw in text.lower() for kw in ["sms", "draft", "broadcast", "notification", "alert"])
    
    if not has_draft:
        yield Event(output=node_input)
        return

    # If we need approval
    if not ctx.resume_inputs or "approved" not in ctx.resume_inputs:
        yield RequestInput(
            interrupt_id="approved",
            message=f"⚠️ CRITICAL: Please review the following emergency draft before broadcasting:\n\n{text}\n\nDo you approve sending this message? (yes/no)"
        )
        return

    user_response = ctx.resume_inputs["approved"].strip().lower()
    if user_response in ["yes", "y", "approve"]:
        msg = f"✅ Emergency broadcast APPROVED and sent:\n\n{text}"
        yield Event(output=msg)
    else:
        msg = f"❌ Emergency broadcast REJECTED by operator. Status: Aborted.\nOriginal Draft:\n{text}"
        yield Event(output=msg)

# =====================================================================
# 4. ADK 2.0 Workflow Definition
# =====================================================================

root_agent = Workflow(
    name="disaster_navigator_workflow",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {"SECURITY_EVENT": security_warning, "VALID": disaster_orchestrator}),
        (disaster_orchestrator, human_approval_checkpoint),
        (human_approval_checkpoint, final_output),
        (security_warning, final_output)
    ]
)

app = App(
    root_agent=root_agent,
    name="app",
)
