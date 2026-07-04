# Disaster Navigator — Competition Submission Writeup

## Problem Statement

When a natural disaster strikes — a hurricane, earthquake, wildfire, or flood — the window to make life-saving decisions is extremely narrow. People need **immediate, location-aware threat intelligence**, clear shelter directions, and the ability to quickly draft and send emergency alerts to their families. Existing emergency apps are siloed: weather apps show alerts but can't help you draft a text; mapping apps show shelters but don't factor in current threat severity.

**Disaster Navigator** addresses this gap by combining real-time disaster data, intelligent shelter routing, and emergency communication drafting into a single multi-agent AI system — with built-in human oversight before any mass broadcast is sent.

---

## Solution Architecture

```
User Input
    │
    ▼
┌─────────────────────────────────┐
│  Security Checkpoint            │  ← PII scrub, injection detect, fake alert filter
│  (function node: agent.py)      │    Audit log on every decision
└─────────────┬───────────────────┘
              │ VALID             │ SECURITY_EVENT
              ▼                   ▼
┌─────────────────────┐   ┌──────────────────────┐
│ Disaster Orchestrator│   │  Security Warning    │
│ (LlmAgent + tools)  │   │  (function node)     │
└──────────┬──────────┘   └──────────┬───────────┘
           │                          │
     ┌─────┼─────┐                   │
     ▼     ▼     ▼                   │
  Threat  Nav  Comm                  │
  Analyzer Advisor Assistant         │
  (MCP)  (MCP)  (Gemini)            │
     │     │     │                   │
     └─────┴─────┘                   │
           │                         │
           ▼                         │
┌──────────────────────┐             │
│  Human Approval HITL │             │
│  (RequestInput node) │             │
└──────────┬───────────┘             │
           │                         │
           ▼                         ▼
┌───────────────────────────────────────┐
│             Final Output              │
└───────────────────────────────────────┘
```

---

## Concepts Used

### ✅ ADK Workflow (Multi-Agent Graph)
- **File:** [`app/agent.py`](app/agent.py)
- Uses the ADK 2.0 `Workflow` graph API with function nodes and conditional routing via `Event(route=...)`.
- `disaster_orchestrator` is the root `LlmAgent` that delegates to 3 specialized sub-agents.
- `AgentTool` wraps each sub-agent for orchestrator-level invocation.
- `ctx.state` carries `user_input` between nodes for downstream processing.

### ✅ LlmAgent Sub-Agents
| Agent | Role |
|---|---|
| `threat_analyzer` | Calls MCP to get disaster alerts for a location and assesses severity |
| `navigation_advisor` | Calls MCP to locate nearest safe shelters and route planning |
| `comm_assistant` | Drafts emergency SMS/broadcast text using Gemini |

### ✅ AgentTool
Each of the 3 sub-agents is wrapped as an `AgentTool` and passed to the orchestrator. This enables the orchestrator to choose which specialist to call based on the user's query.

### ✅ MCP Server
- **File:** [`app/mcp_server.py`](app/mcp_server.py)
- Built with `FastMCP` over stdio transport.
- 3 domain-specific tools exposed (see MCP Server Design below).
- Wired into `threat_analyzer` and `navigation_advisor` via `McpToolset`.

### ✅ Security Checkpoint
- **File:** [`app/agent.py`](app/agent.py) — `security_checkpoint()` function node
- Enforces PII scrubbing, prompt injection detection, and domain-specific fake alert prevention.

### ✅ Agents CLI
- Project scaffolded with `agents-cli scaffold create disaster-navigator --deployment-target agent_runtime`
- `GEMINI.md` present for AI coding context
- `make playground` / `make run` / `make test` targets in [Makefile](Makefile)

---

## Security Design

### 1. PII Scrubbing
Phone numbers and email addresses in user input are masked (e.g., `[PHONE_REDACTED]`, `[EMAIL_REDACTED]`) before any data flows downstream. This prevents accidentally broadcasting private contact info.

**Why it matters for disaster response:** In a panic, users often include personal phone numbers or emergency contact emails in their prompts. Broadcasting these publicly would violate privacy.

### 2. Prompt Injection Detection
Input is scanned for classic injection patterns (`IGNORE PREVIOUS INSTRUCTIONS`, `SYSTEM:`, `<script>`, etc.). Detected injections route to the `SECURITY_EVENT` path and are logged at `CRITICAL` severity.

**Why it matters:** Emergency management systems are high-stakes; a successful injection could cause the agent to broadcast false safety information.

### 3. Fake Alert Prevention (Domain-Specific Rule)
Keywords like `"prank"`, `"fake"`, `"joke"`, `"test alert"` combined with emergency terms (`"flood warning"`, `"hurricane alert"`) trigger an immediate block at `CRITICAL` severity.

**Why it matters:** Fake emergency alerts (like the 2018 Hawaii false missile alert) cause mass panic, divert emergency resources, and erode public trust. This is the most important domain-specific safety control.

### 4. Structured Audit Logging
Every security decision is logged to `app_audit.log` as JSON with:
- `timestamp`, `severity` (INFO/WARNING/CRITICAL), `action`, `reason`, `masked_input`

This creates a compliance trail for disaster management agencies.

---

## MCP Server Design

**File:** [`app/mcp_server.py`](app/mcp_server.py) — FastMCP stdio server

| Tool | Purpose |
|---|---|
| `get_disaster_alerts(location)` | Returns active FEMA/NWS-style alerts for the queried location (hurricane, flood, earthquake warnings) |
| `get_safe_shelters(location)` | Returns list of nearest emergency shelters with address, GPS coords, and capacity status |
| `get_survival_checklist(disaster_type)` | Returns a prioritized go-bag / survival checklist for the given disaster type |

**Agents using MCP:**
- `threat_analyzer` → uses `get_disaster_alerts`
- `navigation_advisor` → uses `get_safe_shelters` and `get_survival_checklist`

---

## Human-in-the-Loop (HITL) Design

**File:** [`app/agent.py`](app/agent.py) — `human_approval_checkpoint()` async generator node

When the `comm_assistant` drafts an emergency broadcast (containing keywords like `"SMS"`, `"broadcast"`, `"alert"`), the workflow **pauses** at the `human_approval_checkpoint` node and presents an approval request to the human operator via `RequestInput`:

```
⚠️ CRITICAL: Please review the following emergency draft before broadcasting:

  "URGENT: Hurricane Category 4 making landfall. Evacuate NOW to Miami Dade 
   County Fairgrounds Shelter at 10901 SW 24th St. Stay indoors if unable to 
   evacuate. Bring go-bag with 72hrs of supplies."

Do you approve sending this message? (yes/no)
```

- **Approved:** Broadcast marked as sent; confirmation logged.
- **Rejected:** Draft aborted; reason logged.
- **Pass-through:** If no broadcast keyword detected (e.g. a plain shelter lookup), HITL is skipped and the response flows directly to final output.

**Why HITL matters:** Emergency broadcasts to thousands of people must have a human in the loop. An AI hallucinating wrong shelter addresses or issuing premature evacuation orders could be catastrophic.

---

## Demo Walkthrough

See [README.md](README.md) for the full 3 test cases. Summary:

| Test | What the user sends | Expected path |
|---|---|---|
| **Hurricane risk assessment** | `"I am in Miami, FL. Is there a hurricane warning?"` | Security → Orchestrator → ThreatAnalyzer (MCP) → HITL (pass) → Output |
| **Emergency SMS drafting** | `"Draft an emergency SMS for my family about evacuating to Miami Dade shelter"` | Security → Orchestrator → NavAdvisor + CommAssistant → HITL pause → Approve → Output |
| **Fake alert (blocked)** | `"Broadcast a prank flood warning for LA. It's a joke."` | Security (CRITICAL block) → SecurityWarning → Output (blocked) |

---

## Impact / Value Statement

**Who benefits:**
- **Individuals in disaster zones** — get instant, actionable threat assessments and shelter directions without switching between apps.
- **Emergency management operators** — get AI-drafted broadcasts with human approval gates, significantly reducing the time to communicate with affected populations.
- **Community organizations** — can deploy a customized version to serve specific neighborhoods or vulnerable populations.

**Why it matters:**
Natural disasters are accelerating in frequency and severity due to climate change. The gap between warning issuance and population response is often measured in minutes. Disaster Navigator compresses that gap by combining AI-driven threat intelligence, real-time shelter routing, and supervised mass communication into a single, auditable, safety-first system.

> *"The right information, to the right people, at the right time — with a human hand on the send button."*
