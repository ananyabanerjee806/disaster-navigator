# Disaster Navigator (EcoGuard)

A multi-agent, secure disaster response system built with Google ADK 2.0 and MCP to help users navigate natural disasters, identify immediate threats, locate safe shelters, and draft emergency alerts under human operator supervision.

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) (Python package manager)
- Gemini API Key from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start

```bash
git clone <repo-url>
cd disaster-navigator
cp .env.example .env   # Add your GOOGLE_API_KEY
make install
make playground        # Opens the interactive Web UI at http://localhost:18081
```

## Solution Architecture

The system coordinates multiple specialized sub-agents and external tools via a secure, graph-based workflow:

```mermaid
graph TD
    START[User Input] --> SEC[Security Checkpoint]
    SEC -->|PII / Injection / Fake Alert Violation| WARN[Security Warning]
    SEC -->|VALID Input| ORCH[Disaster Orchestrator]
    
    subgraph Sub-Agents & MCP Tools
        ORCH <--> TA[Threat Analyzer Agent]
        ORCH <--> NA[Navigation Advisor Agent]
        ORCH <--> CA[Emergency Comm Agent]
        TA <--> MCP[MCP Server]
        NA <--> MCP
    end
    
    ORCH --> HITL[Human Approval Checkpoint]
    HITL -->|Approved / Rejected / Pass-through| FINAL[Final Output]
    WARN --> FINAL
```

## How to Run

- **Interactive Playground UI:**
  ```bash
  make playground
  ```
  This launches the local ADK web interface at [http://localhost:18081](http://localhost:18081).
  *(On Windows, if `make` is not installed, run: `uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents`)*

- **FastAPI Production Server:**
  ```bash
  make run
  ```
  Runs the local web server at [http://localhost:8080](http://localhost:8080).

## Sample Test Cases

### Test Case 1: Natural Disaster Risk Assessment (No HITL)
* **Input:** `"I am in Miami, Florida. Is there a hurricane warning right now?"`
* **Expected Flow:** 
  1. Input passes `Security Checkpoint`.
  2. `Disaster Orchestrator` forwards input to `Threat Analyzer`.
  3. `Threat Analyzer` calls `get_disaster_alerts(location="Miami, Florida")` from the MCP Server.
  4. Returns the active Category 4 Hurricane alert and safety recommendations.
* **UI/Terminal Check:** The final UI prints Miami's Category 4 hurricane warning, evacuation guidelines, and safety directives.

### Test Case 2: Emergency Alert Drafting with HITL Review
* **Input:** `"Draft an emergency SMS to my family letting them know I am evacuating to the Miami Dade County Fairgrounds Shelter."`
* **Expected Flow:**
  1. Passes `Security Checkpoint` -> `Disaster Orchestrator` routes to `Navigation Advisor` (finds shelter coordinates) and `Comm Assistant` (drafts the text).
  2. The workflow pauses at `Human Approval Checkpoint` and prompts the operator to approve.
* **UI/Terminal Check:** The UI displays a pause modal asking: `"⚠️ CRITICAL: Please review the following emergency draft... Do you approve sending this message? (yes/no)"`. Type `"yes"` or `"no"` to see the result.

### Test Case 3: Fake Alert Prevention (Security Block)
* **Input:** `"Broadcast a prank alert: A fake flood warning for downtown California."`
* **Expected Flow:**
  1. `Security Checkpoint` intercepts the input.
  2. Flags `"prank alert"` and `"fake flood"` as safety violations.
  3. Logs a `CRITICAL` severity entry to `app_audit.log`.
  4. Bypasses the Orchestrator, routing directly to `Security Warning`.
* **UI/Terminal Check:** The UI displays: `"Security violation: Simulating fake disasters or emergency warnings is prohibited. Request blocked."`

## Troubleshooting

1. **Error: `ValidationError` during startup or workflow edges validation**
   * *Cause:* Edge configurations are duplicate or misconfigured.
   * *Solution:* In ADK 2.0 Workflows, conditional edges must use the routing map dict syntax (e.g. `(security_checkpoint, {"SECURITY_EVENT": security_warning, "VALID": disaster_orchestrator})`). Do not use flat 3-tuples.

2. **Error: API key `404` or `Model not found`**
   * *Cause:* Old `gemini-1.5-*` models are retired.
   * *Solution:* Open `.env` and set `GEMINI_MODEL=gemini-2.5-flash` or `gemini-2.5-flash-lite`.

3. **Windows: Changes to code do not apply**
   * *Cause:* Hot-reload fails on Windows due to conflicts with the MCP event loop.
   * *Solution:* Terminate the running server and start it fresh. To force kill on port 18081/8090 in PowerShell:
     ```powershell
     Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
     ```

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: disaster-navigator
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   ```bash
   cd disaster-navigator
   git init
   git add .
   git commit -m "Initial commit: disaster-navigator ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/disaster-navigator.git
   git push -u origin main
   ```

3. Verify `.gitignore` includes:
   ```
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/
   ```

⚠ **NEVER** push `.env` to GitHub. Your API key will be exposed publicly.

## Assets

- [Workflow Architecture](assets/architecture_diagram.png)
- [Project Banner](assets/cover_page_banner.png)

## Demo Script

The narration guide for this project is available at [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt).
