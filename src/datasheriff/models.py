from enum import Enum
from typing import List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field

class IncidentSeverity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

class IncidentStatus(str, Enum):
    detected = "detected"
    investigating = "investigating"
    fix_generated = "fix_generated"
    resolved = "resolved"
    written_back = "written_back"

class FixType(str, Enum):
    dbt_fix = "dbt_fix"
    airflow_patch = "airflow_patch"
    github_pr = "github_pr"

class SchemaField(BaseModel):
    name: str
    type: str
    description: Optional[str] = None
    nullable: bool = True

class DataAsset(BaseModel):
    urn: str
    name: str
    platform: str
    type: str
    owners: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)

class LineageNode(BaseModel):
    asset: DataAsset
    upstream_urns: List[str] = Field(default_factory=list)
    downstream_urns: List[str] = Field(default_factory=list)

class BlastRadius(BaseModel):
    epicenter_urn: str
    affected_assets: List[DataAsset] = Field(default_factory=list)
    ml_models_at_risk: List[DataAsset] = Field(default_factory=list)
    total_affected_count: int = 0

class FixArtifact(BaseModel):
    type: FixType
    content: str
    file_path: Optional[str] = None
    pr_url: Optional[str] = None

class IncidentReport(BaseModel):
    id: str
    title: str
    severity: IncidentSeverity
    status: IncidentStatus
    epicenter: str
    blast_radius: BlastRadius
    root_cause: Optional[str] = None
    fix_artifacts: List[FixArtifact] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    datahub_incident_urn: Optional[str] = None

class AgentTrace(BaseModel):
    agent_name: str
    action: str
    input: str
    output: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    duration_ms: int
