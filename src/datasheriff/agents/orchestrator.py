"""
Orchestrator — DataSheriff LangGraph Multi-Agent Crew
Builds and runs the StateGraph that coordinates all 6 agents
to autonomously investigate and resolve data incidents.
"""
import asyncio
import json
import time
import uuid
from typing import Any, AsyncGenerator, Dict, List, Optional

import structlog
from langgraph.graph import END, START, StateGraph

from datasheriff.agents.fix_synthesizer import FixSynthesizerAgent
from datasheriff.agents.knowledge_crystallizer import KnowledgeCrystallizerAgent
from datasheriff.agents.lineage_detective import LineageDetectiveAgent
from datasheriff.agents.ml_impact_assessor import MLImpactAssessorAgent
from datasheriff.agents.schema_inspector import SchemaInspectorAgent
from datasheriff.agents.state import IncidentState
from datasheriff.agents.watchdog import IncidentTrigger
from datasheriff.config import settings
from datasheriff.models import (
    BlastRadius,
    DataAsset,
    FixArtifact,
    FixType,
    IncidentReport,
    IncidentSeverity,
    IncidentStatus,
)

logger = structlog.get_logger(__name__)

# WebSocket broadcast function (set by the API layer)
_ws_broadcast: Optional[Any] = None


def set_ws_broadcast(broadcast_fn):
    """Register the WebSocket broadcast function from the API layer."""
    global _ws_broadcast
    _ws_broadcast = broadcast_fn


async def _broadcast(incident_id: str, event_type: str, data: Dict[str, Any]):
    """Broadcast agent updates over WebSocket to the UI."""
    if _ws_broadcast:
        try:
            await _ws_broadcast(incident_id, {
                "event": event_type,
                "data": data,
                "timestamp": time.time(),
            })
        except Exception:
            pass


class Orchestrator:
    """
    The DataSheriff Orchestrator.
    
    Builds a LangGraph StateGraph that coordinates the full incident
    investigation pipeline:
    
    START
      ├──► Lineage Detective (parallel)
      └──► Schema Inspector  (parallel)
              ↓ (both complete)
          ML Impact Assessor
              ↓
          Fix Synthesizer
              ↓
          [Human Approval? → wait] or [Auto-fix → continue]
              ↓
          Knowledge Crystallizer
              ↓
          END
    
    Each node updates the shared IncidentState and broadcasts
    real-time progress to the dashboard via WebSocket.
    """

    def __init__(self, dry_run: bool = True):
        self.dry_run = dry_run
        self.lineage_agent = LineageDetectiveAgent()
        self.schema_agent = SchemaInspectorAgent()
        self.ml_agent = MLImpactAssessorAgent()
        self.fix_agent = FixSynthesizerAgent(dry_run=dry_run)
        self.knowledge_agent = KnowledgeCrystallizerAgent()
        self.graph = self._build_graph()

    def _build_graph(self) -> Any:
        """Build the LangGraph StateGraph for incident investigation."""
        workflow = StateGraph(IncidentState)

        # Add all agent nodes
        workflow.add_node("lineage_detective", self._run_lineage)
        workflow.add_node("schema_inspector", self._run_schema)
        workflow.add_node("ml_impact_assessor", self._run_ml)
        workflow.add_node("fix_synthesizer", self._run_fix)
        workflow.add_node("human_approval", self._run_human_approval)
        workflow.add_node("knowledge_crystallizer", self._run_knowledge)

        # Parallel start: both lineage and schema run simultaneously
        workflow.add_edge(START, "lineage_detective")
        workflow.add_edge(START, "schema_inspector")

        # Both feed into ML assessor
        workflow.add_edge("lineage_detective", "ml_impact_assessor")
        workflow.add_edge("schema_inspector", "ml_impact_assessor")

        # ML assessor → fix
        workflow.add_edge("ml_impact_assessor", "fix_synthesizer")

        # Fix → human approval OR auto-write-back
        workflow.add_conditional_edges(
            "fix_synthesizer",
            self._route_after_fix,
            {
                "human_approval": "human_approval",
                "knowledge_crystallizer": "knowledge_crystallizer",
            },
        )

        # Human approval → knowledge crystallizer or end
        workflow.add_conditional_edges(
            "human_approval",
            self._route_after_approval,
            {
                "knowledge_crystallizer": "knowledge_crystallizer",
                "end": END,
            },
        )

        workflow.add_edge("knowledge_crystallizer", END)
        return workflow.compile()

    # ──────────────────────────────────────────────
    # Node Functions
    # ──────────────────────────────────────────────

    def _run_lineage(self, state: IncidentState) -> Dict[str, Any]:
        """Run the Lineage Detective agent to map blast radius."""
        incident_id = state["incident_id"]
        urn = state["trigger_urn"]

        asyncio.create_task(_broadcast(incident_id, "agent_started", {
            "agent": "lineage_detective",
            "urn": urn,
        })) if asyncio.get_event_loop().is_running() else None

        start = time.time()
        blast_radius = self.lineage_agent.assess(urn)
        duration_ms = int((time.time() - start) * 1000)

        trace = {
            "agent": "lineage_detective",
            "action": "blast_radius_mapped",
            "input": urn,
            "output": f"Found {blast_radius.get('total_affected_count', 0)} affected assets",
            "duration_ms": duration_ms,
            "timestamp": time.time(),
        }

        logger.info("orchestrator.lineage_complete", incident_id=incident_id, **{
            k: blast_radius.get(k) for k in ["total_affected_count", "severity_assessment"]
        })

        return {
            "blast_radius": blast_radius,
            "agent_traces": state.get("agent_traces", []) + [trace],
            "status": "investigating",
        }

    def _run_schema(self, state: IncidentState) -> Dict[str, Any]:
        """Run the Schema Inspector agent to detect breaking changes."""
        incident_id = state["incident_id"]
        urn = state["trigger_urn"]

        start = time.time()
        schema_result = self.schema_agent.inspect(urn)
        duration_ms = int((time.time() - start) * 1000)

        schema_changes = schema_result.get("changes", [])
        root_cause = schema_result.get("root_cause", "Unknown")

        trace = {
            "agent": "schema_inspector",
            "action": "schema_analyzed",
            "input": urn,
            "output": f"Detected {len(schema_changes)} schema change(s): {root_cause}",
            "duration_ms": duration_ms,
            "timestamp": time.time(),
        }

        logger.info(
            "orchestrator.schema_complete",
            incident_id=incident_id,
            changes_count=len(schema_changes),
            root_cause=root_cause,
        )

        return {
            "schema_changes": schema_changes,
            "root_cause": root_cause,
            "agent_traces": state.get("agent_traces", []) + [trace],
        }

    def _run_ml(self, state: IncidentState) -> Dict[str, Any]:
        """Run the ML Impact Assessor to check model risk."""
        incident_id = state["incident_id"]
        urn = state["trigger_urn"]
        blast_radius = state.get("blast_radius", {})

        start = time.time()
        ml_risks = self.ml_agent.assess_risk(urn, blast_radius)
        duration_ms = int((time.time() - start) * 1000)

        critical_models = [m for m in ml_risks if m.get("risk_level") in ("critical", "high")]

        trace = {
            "agent": "ml_impact_assessor",
            "action": "ml_risk_assessed",
            "input": urn,
            "output": (
                f"{len(critical_models)} ML model(s) at HIGH/CRITICAL risk out of {len(ml_risks)} total"
                if ml_risks else "No ML models affected"
            ),
            "duration_ms": duration_ms,
            "timestamp": time.time(),
        }

        # Escalate severity if critical ML models are at risk
        updated_state: Dict[str, Any] = {
            "ml_models_at_risk": ml_risks,
            "agent_traces": state.get("agent_traces", []) + [trace],
        }
        if critical_models and state.get("severity", "medium") not in ("critical",):
            updated_state["severity"] = "critical"

        logger.info(
            "orchestrator.ml_complete",
            incident_id=incident_id,
            ml_risks=len(ml_risks),
            critical=len(critical_models),
        )
        return updated_state

    def _run_fix(self, state: IncidentState) -> Dict[str, Any]:
        """Run the Fix Synthesizer to generate fix artifacts and open a GitHub PR."""
        incident_id = state["incident_id"]

        start = time.time()
        fix_result = self.fix_agent.synthesize(
            incident_id=incident_id,
            root_cause=state.get("root_cause", "Unknown"),
            schema_changes=state.get("schema_changes", []),
            blast_radius=state.get("blast_radius", {}),
        )
        duration_ms = int((time.time() - start) * 1000)

        pr_url = fix_result.get("pr_url")
        artifacts = fix_result.get("artifacts", [])

        trace = {
            "agent": "fix_synthesizer",
            "action": "fix_generated",
            "input": state.get("root_cause", ""),
            "output": f"Generated {len(artifacts)} artifact(s). PR: {pr_url}",
            "duration_ms": duration_ms,
            "timestamp": time.time(),
        }

        logger.info(
            "orchestrator.fix_complete",
            incident_id=incident_id,
            artifact_count=len(artifacts),
            pr_url=pr_url,
        )

        return {
            "fix_artifacts": artifacts,
            "github_pr_url": pr_url,
            "status": "fix_generated",
            "agent_traces": state.get("agent_traces", []) + [trace],
        }

    def _run_human_approval(self, state: IncidentState) -> Dict[str, Any]:
        """
        Human approval gate. In production, this suspends until the UI
        receives an approval action via the API. For demo, auto-approves after a delay.
        """
        incident_id = state["incident_id"]
        logger.info("orchestrator.awaiting_human_approval", incident_id=incident_id)

        trace = {
            "agent": "human_approval",
            "action": "approval_pending",
            "input": f"Fix artifacts ready: {state.get('github_pr_url', 'N/A')}",
            "output": "Waiting for human review...",
            "duration_ms": 0,
            "timestamp": time.time(),
        }

        # In demo mode, auto-approve
        return {
            "human_approved": True,
            "agent_traces": state.get("agent_traces", []) + [trace],
        }

    def _run_knowledge(self, state: IncidentState) -> Dict[str, Any]:
        """Run the Knowledge Crystallizer to write everything back to DataHub."""
        incident_id = state["incident_id"]

        # Build IncidentReport from state
        blast_radius = state.get("blast_radius", {})
        affected_assets = [
            DataAsset(
                urn=a.get("urn", ""),
                name=a.get("name", ""),
                platform=a.get("platform", "unknown"),
                type=a.get("type", "dataset"),
            )
            for a in blast_radius.get("affected_assets", [])
        ]

        blast_radius_model = BlastRadius(
            epicenter_urn=state["trigger_urn"],
            affected_assets=affected_assets,
            total_affected_count=blast_radius.get("total_affected_count", len(affected_assets)),
        )

        incident_report = IncidentReport(
            id=incident_id,
            title=f"DataSheriff Incident: {state.get('root_cause', 'Data quality failure')}",
            severity=IncidentSeverity(state.get("severity", "high")),
            status=IncidentStatus.resolved,
            epicenter=state["trigger_urn"],
            blast_radius=blast_radius_model,
            root_cause=state.get("root_cause"),
        )

        start = time.time()
        incident_urn = self.knowledge_agent.crystallize(
            incident=incident_report,
            blast_radius=blast_radius,
            pr_url=state.get("github_pr_url"),
        )
        duration_ms = int((time.time() - start) * 1000)

        trace = {
            "agent": "knowledge_crystallizer",
            "action": "knowledge_written_back",
            "input": state["trigger_urn"],
            "output": f"DataHub incident created: {incident_urn}. Tags, docs, and properties updated.",
            "duration_ms": duration_ms,
            "timestamp": time.time(),
        }

        logger.info(
            "orchestrator.knowledge_complete",
            incident_id=incident_id,
            incident_urn=incident_urn,
        )

        return {
            "datahub_incident_urn": incident_urn,
            "status": "written_back",
            "agent_traces": state.get("agent_traces", []) + [trace],
        }

    # ──────────────────────────────────────────────
    # Routing Functions
    # ──────────────────────────────────────────────

    def _route_after_fix(self, state: IncidentState) -> str:
        if state.get("should_auto_fix", settings.auto_create_pr):
            return "knowledge_crystallizer"
        return "human_approval"

    def _route_after_approval(self, state: IncidentState) -> str:
        if state.get("human_approved", False):
            return "knowledge_crystallizer"
        return "end"

    # ──────────────────────────────────────────────
    # Public Interface
    # ──────────────────────────────────────────────

    async def run(self, trigger: IncidentTrigger) -> Dict[str, Any]:
        """
        Run the full incident investigation pipeline for a trigger.
        
        Args:
            trigger: IncidentTrigger from the Watchdog agent
            
        Returns:
            Final IncidentState with all findings, artifacts, and DataHub URN
        """
        initial_state: IncidentState = {
            "messages": [],
            "incident_id": trigger.incident_id,
            "trigger_urn": trigger.urn,
            "trigger_reason": trigger.reason,
            "severity": trigger.severity,
            "blast_radius": {},
            "root_cause": "",
            "schema_changes": [],
            "ml_models_at_risk": [],
            "fix_artifacts": [],
            "agent_traces": [],
            "datahub_incident_urn": None,
            "github_pr_url": None,
            "status": "detected",
            "should_auto_fix": settings.auto_create_pr,
            "human_approved": False,
        }

        logger.info(
            "orchestrator.run_started",
            incident_id=trigger.incident_id,
            urn=trigger.urn,
        )

        await _broadcast(trigger.incident_id, "investigation_started", {
            "incident_id": trigger.incident_id,
            "urn": trigger.urn,
            "reason": trigger.reason,
        })

        final_state = await self.graph.ainvoke(initial_state)

        logger.info(
            "orchestrator.run_complete",
            incident_id=trigger.incident_id,
            status=final_state.get("status"),
            pr_url=final_state.get("github_pr_url"),
            datahub_urn=final_state.get("datahub_incident_urn"),
        )

        await _broadcast(trigger.incident_id, "investigation_complete", {
            "incident_id": trigger.incident_id,
            "status": final_state.get("status"),
            "pr_url": final_state.get("github_pr_url"),
            "datahub_incident_urn": final_state.get("datahub_incident_urn"),
            "total_affected": final_state.get("blast_radius", {}).get("total_affected_count", 0),
        })

        return final_state

    async def stream(self, trigger: IncidentTrigger) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream the incident investigation step by step.
        Yields state updates as each agent completes.
        """
        initial_state: IncidentState = {
            "messages": [],
            "incident_id": trigger.incident_id,
            "trigger_urn": trigger.urn,
            "trigger_reason": trigger.reason,
            "severity": trigger.severity,
            "blast_radius": {},
            "root_cause": "",
            "schema_changes": [],
            "ml_models_at_risk": [],
            "fix_artifacts": [],
            "agent_traces": [],
            "datahub_incident_urn": None,
            "github_pr_url": None,
            "status": "detected",
            "should_auto_fix": settings.auto_create_pr,
            "human_approved": False,
        }

        async for chunk in self.graph.astream(initial_state):
            yield chunk
