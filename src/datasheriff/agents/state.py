from typing import TypedDict, Annotated, List, Optional, Dict, Any
from langgraph.graph.message import add_messages

class IncidentState(TypedDict):
    messages: Annotated[list, add_messages]
    incident_id: str
    trigger_urn: str
    trigger_reason: str
    severity: str
    blast_radius: Dict[str, Any]
    root_cause: str
    schema_changes: List[Dict[str, Any]]
    ml_models_at_risk: List[Dict[str, Any]]
    fix_artifacts: List[Dict[str, Any]]
    agent_traces: List[Dict[str, Any]]
    datahub_incident_urn: Optional[str]
    github_pr_url: Optional[str]
    status: str
    should_auto_fix: bool
    human_approved: bool
