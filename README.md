# 🔫 DataSheriff
### Autonomous Data Incident Command Center powered by DataHub

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![DataHub](https://img.shields.io/badge/Built_with-DataHub-orange)](https://datahub.io)
[![LangGraph](https://img.shields.io/badge/Agents-LangGraph-green)](https://github.com/langchain-ai/langgraph)

> **"When your data breaks at 3am, DataSheriff already knows why, who to tell, and how to fix it."**

DataSheriff is a multi-agent system that acts as an **autonomous Data Incident Commander** for modern data teams. It detects data quality failures in DataHub, investigates the root cause across your entire data stack using a crew of 6 specialized AI agents, generates production-ready fix artifacts, and permanently writes the knowledge back into DataHub so every future agent and engineer inherits the experience.

**[🎬 Judge walkthrough](#judge-walkthrough) | [🚀 Quick Start](#quick-start) | [🏗️ Architecture](#architecture) | [📦 Generated evidence](./examples/)**

---

## 🎬 Judge walkthrough

**Primary challenge:** Agents That Do Real Work

**Also demonstrates:** metadata-aware code generation and production ML protection

In under 60 seconds, the dashboard proves the complete loop:

1. Open the critical **Customer key contract broken** incident.
2. Watch six explainable agent steps, each labeled with its DataHub evidence source.
3. Inspect the three merge-ready artifacts generated from real schema and lineage context.
4. Review the **DataHub write-back receipt**: incident entity, failure-mode tag, documentation, custom properties, and blast-radius tags.
5. Approve the fix to cross the human safety gate and commit the operational memory.

The UI automatically falls back to a clearly labeled guided DataHub snapshot when the API is unavailable, so judges can evaluate the full product story without credentials. With the stack running, the same screens consume the FastAPI endpoints.

---

## ✨ What Makes DataSheriff Unique

| Feature | DataSheriff | Traditional Alerting | Manual Investigation |
|---|---|---|---|
| Detection | ✅ Automatic (DataHub assertions) | ✅ Alerts only | ❌ Reactive |
| Root Cause | ✅ Autonomous (6 agents) | ❌ Manual | ❌ Manual (hours) |
| Blast Radius | ✅ Real-time lineage graph | ❌ Unknown | ❌ Manual (hours) |
| ML Impact | ✅ Full ML lineage traversal | ❌ None | ❌ Missed often |
| Fix Generation | ✅ Real dbt/Airflow code | ❌ None | ❌ Manual |
| GitHub PR | ✅ Automated | ❌ None | ❌ Manual |
| Knowledge Retained | ✅ Written back to DataHub | ❌ Lost | ❌ Lost |
| **Time to Fix** | **⚡ < 5 minutes** | N/A | ⏰ 4-8 hours |

---

## 🏗️ Architecture

DataSheriff uses a **LangGraph StateGraph** to coordinate 6 specialized agents in a multi-step pipeline:

```
                    DataHub Context Graph
                           │
                    ┌──────▼──────┐
                    │  Watchdog   │  ← Always-on poller
                    │   Agent     │    (quality assertions,
                    └──────┬──────┘     SLA breaches)
                           │ IncidentTrigger
              ┌────────────▼────────────┐
              │   LangGraph StateGraph  │
              │                         │
    ┌─────────▼─────┐   ┌──────────────▼──┐
    │   Lineage     │   │    Schema        │  ← PARALLEL
    │   Detective   │   │    Inspector     │
    │  (blast radius│   │  (what changed?) │
    │   mapping)    │   │                  │
    └─────────┬─────┘   └──────────────┬──┘
              └────────────┬────────────┘
                    ┌──────▼──────┐
                    │  ML Impact  │
                    │  Assessor   │  ← Model risk scoring
                    └──────┬──────┘
                    ┌──────▼──────┐
                    │    Fix      │
                    │ Synthesizer │  ← dbt fix + GitHub PR
                    └──────┬──────┘
                    [Human Approval optional]
                    ┌──────▼──────┐
                    │  Knowledge  │
                    │Crystallizer │  ← Writes back to DataHub
                    └──────┬──────┘
                           │
                    DataHub Context Graph
                    (now smarter than before)
```

### The Institutional Memory Loop (The Key Innovation)

Every resolved incident is written back into DataHub's context graph:
- **Incident entity** created and linked to the affected asset
- **Tags** added: `datasheriff-incident-prone`, `datasheriff-failure-column-renamed`
- **Documentation** updated with "Known Failure Modes" section
- **Custom properties** set: `last_incident_date`, `last_incident_cause`, `last_incident_pr`
- **47 blast radius assets** tagged: `datasheriff-blast-radius`

Next time an agent investigates this asset, it immediately inherits all this knowledge. **DataHub gets smarter after every incident.**

---

## 🤖 The Agent Crew

### 🐕 Watchdog Agent
Polls DataHub every 30 seconds for anomalies:
- Failed quality assertions (null checks, SQL assertions, volume assertions)
- SLA/freshness breaches (dataset stale beyond expected window)
- Schema drift detection
- Significant row count drops (>20%)

### 🔍 Lineage Detective Agent
Uses DataHub's **lineage graph via MCP Server** to map the full blast radius:
- Traverses downstream lineage up to 3 hops
- Counts affected: datasets, dashboards, charts, ML features, ML models
- Identifies all owners to notify
- Uses Claude Sonnet with tool-calling loop

### 🔬 Schema Inspector Agent
Detects exactly what changed in the schema:
- Column renames, type changes, dropped columns
- Added NOT NULL constraints
- Cross-references dbt model definitions with DataHub schema history
- Returns severity-ranked list of changes

### 🤖 ML Impact Assessor Agent
Protects ML models in production:
- Uses DataHub's **end-to-end ML lineage** (training data → features → models → deployments)
- Checks if broken upstream data feeds into active ML model features
- Calculates risk score per model: `low/medium/high/critical`
- Considers: feature freshness windows, last training date, production status

### 🔧 Fix Synthesizer Agent
Generates production-ready fix artifacts using **real DataHub schema metadata**:
- **dbt SQL fix**: corrected model with backward-compatible column alias
- **dbt schema.yml**: updated column definitions
- **Airflow null check patch**: defensive SQL sensor to catch future issues
- **GitHub PR**: branch, commit, PR with full incident context and labels

### 💾 Knowledge Crystallizer Agent
Writes everything back to DataHub:
- Creates DataHub Incident entity
- Tags affected assets
- Updates documentation
- Sets custom properties
- Tags blast radius assets

---

## 📦 Sample Outputs

See the [`examples/`](./examples/) folder for real artifacts generated by DataSheriff:

- [`example_incident_report.md`](./examples/example_incident_report.md) — Full incident report with blast radius, root cause, ML impact
- [`example_dbt_fix.sql`](./examples/example_dbt_fix.sql) — Production-ready dbt model fix (column rename handling)
- [`example_airflow_patch.py`](./examples/example_airflow_patch.py) — Airflow DAG with defensive null check sensors

---

## 🚀 Quick Start

### Prerequisites
- Docker + Docker Compose
- Python 3.11+
- Anthropic API key (for Claude Sonnet)
- (Optional) GitHub token for real PR creation
- (Optional) Slack bot token for notifications

### 1. Clone & Configure
```bash
git clone https://github.com/ChaitanyaManik17/datasheriff.git
cd datasheriff
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start Everything (One Command)
```bash
docker-compose up -d
```

This starts:
- **DataHub** (GMS, Frontend, MySQL, Elasticsearch, Kafka, Neo4j)
- **DataSheriff API** (FastAPI + WebSocket server)
- **DataSheriff UI** (Next.js dashboard)
- **Postgres** (sample data warehouse)

### 3. Load Sample Data & Run Demo
```bash
# Load sample DataHub metadata (orders pipeline + ML model lineage)
python demo/load_sample_data.py

# Simulate a data incident (column rename in production)
bash demo/simulate_incident.sh

# Watch DataSheriff spring into action in the dashboard
open http://localhost:3000
```

### 4. Or Use the CLI
```bash
pip install -e .

# Start the system
datasheriff start

# Manually trigger an incident investigation
datasheriff trigger "urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD)"

# Check status
datasheriff status

# Run the full demo scenario
datasheriff demo
```

---

## 🔌 DataHub Integration

DataSheriff uses the full DataHub context platform:

### MCP Server
Used by the Lineage Detective and Schema Inspector to traverse the lineage graph and retrieve schema metadata via standardized MCP tools.

### Agent Context Kit (`acryl-datahub`)
Used by all agents for:
- `DataHubGraph.execute_graphql()` — lineage traversal, schema history, ML lineage
- `DatahubRestEmitter` — writing incidents, tags, docs, and properties back

### DataHub Skills (Open Source Contribution)
DataSheriff includes a new DataHub Skill: **`datahub-incident-triage`**

See [`skills/datahub-incident-triage/`](./skills/datahub-incident-triage/)

This skill teaches any Claude/Cursor/Windsurf agent how to:
1. Detect data incidents using DataHub assertions
2. Trace lineage to map blast radius
3. Identify root cause from schema history
4. Assess ML model impact
5. Generate fix artifacts
6. Write knowledge back to DataHub

---

## 💼 Business Value

| Metric | Without DataSheriff | With DataSheriff |
|---|---|---|
| MTTR (Mean Time to Resolve) | 4–8 hours | **< 5 minutes** |
| Blast radius discovery | Hours of manual lineage tracing | **< 30 seconds** |
| ML model protection | Missed (silent degradation) | **Automatic risk scoring** |
| Knowledge retained | Lost after incident | **Permanently in DataHub** |
| Engineer hours per incident | 8–16 hours | **~0 (review PR only)** |
| Cost of average data incident | $50K–$500K | **< $1K (review time only)** |

DataHub powers data stacks at **Apple, Pinterest, Netflix, and 500+ companies**. Every one of them faces data incidents. DataSheriff makes those incidents self-resolving.

---

## 🏆 Hackathon Challenges Addressed

DataSheriff covers **all four hackathon challenge tracks**:

1. **✅ Agents That Do Real Work** — Multi-agent crew that autonomously investigates and resolves data incidents
2. **✅ Metadata-Aware Code Generation** — Fix Synthesizer generates dbt SQL and Airflow DAGs grounded in real DataHub schemas
3. **✅ Production ML Agents** — ML Impact Assessor uses DataHub's end-to-end ML lineage to protect models
4. **✅ Open Wildcard** — Novel "incident commander" use case with institutional memory loop

**Open Source Contribution:** New DataHub Skill `datahub-incident-triage` in [`skills/`](./skills/)

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Agent Orchestration | LangGraph (StateGraph, parallel nodes) |
| LLM | Claude Sonnet (tool-calling agent loop) |
| DataHub Integration | `acryl-datahub` SDK (MCP Server + Agent Context Kit) |
| API Server | FastAPI + WebSocket (real-time streaming) |
| Database | SQLAlchemy + SQLite (async) |
| GitHub PR | PyGitHub |
| Notifications | Slack Block Kit |
| UI Dashboard | Next.js 14 + Tailwind CSS |
| Demo Data Stack | Docker Compose (DataHub + dbt + Postgres) |
| Code Quality | Pydantic v2, structlog, tenacity |

---

## 📁 Repository Structure

```
datasheriff/
├── README.md
├── LICENSE                              # Apache 2.0
├── pyproject.toml                       # Python dependencies
├── docker-compose.yml                   # Full stack: DataHub + DataSheriff
├── Dockerfile                           # DataSheriff API container
├── .env.example                         # Configuration template
│
├── src/datasheriff/
│   ├── config.py                        # Pydantic settings
│   ├── models.py                        # Pydantic data models
│   ├── datahub_client.py                # Full DataHub SDK integration
│   ├── notifications.py                 # Slack notifier
│   ├── cli.py                           # Rich CLI interface
│   │
│   ├── agents/
│   │   ├── state.py                     # LangGraph shared state
│   │   ├── watchdog.py                  # Anomaly detection poller
│   │   ├── lineage_detective.py         # Blast radius mapper
│   │   ├── schema_inspector.py          # Schema change detector
│   │   ├── ml_impact_assessor.py        # ML model risk scorer
│   │   ├── fix_synthesizer.py           # Fix generator + GitHub PR
│   │   ├── knowledge_crystallizer.py    # DataHub write-back
│   │   └── orchestrator.py              # LangGraph StateGraph
│   │
│   └── api/
│       ├── main.py                      # FastAPI + WebSocket server
│       └── database.py                  # SQLAlchemy async DB
│
├── skills/
│   └── datahub-incident-triage/         # Open-source DataHub Skill
│       ├── SKILL.md
│       └── workflows/
│
├── ui/                                  # Next.js dashboard
│   ├── app/
│   │   ├── page.tsx                     # Main dashboard
│   │   └── incidents/[id]/page.tsx      # Incident detail
│   ├── components/
│   │   ├── AgentTrace.tsx               # Live agent feed
│   │   ├── IncidentCard.tsx             # Incident list item
│   │   └── FixArtifact.tsx              # Code artifact viewer
│   └── lib/
│       ├── api.ts                       # API client
│       └── mock-data.ts                 # Demo data (works offline)
│
├── demo/
│   ├── simulate_incident.sh             # Trigger demo incident
│   └── load_sample_data.py              # Load DataHub metadata
│
└── examples/                            # Sample generated artifacts
    ├── example_incident_report.md
    ├── example_dbt_fix.sql
    └── example_airflow_patch.py
```

---

## 📄 License

Apache 2.0 — See [LICENSE](./LICENSE)

---

*Built for the DataHub Agent Hackathon 2026.*  
*DataSheriff: The autonomous data incident commander that makes your data stack smarter after every crisis.*
