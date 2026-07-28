"""
DataHub Client — DataSheriff
Full integration with DataHub GMS using acryl-datahub SDK.
Handles lineage traversal, schema history, ML lineage, quality assertions,
freshness signals, and writing incident knowledge back to the graph.
"""
import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import structlog
from datahub.emitter.mce_builder import make_tag_urn, make_dataset_urn
from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.emitter.rest_emitter import DatahubRestEmitter
from datahub.ingestion.graph.client import DataHubGraph, DataHubGraphConfig
from datahub.metadata.schema_classes import (
    AuditStampClass,
    ChangeTypeClass,
    DatasetPropertiesClass,
    EditableDatasetPropertiesClass,
    GlobalTagsClass,
    IncidentInfoClass,
    IncidentSourceInfoClass,
    IncidentSourceTypeClass,
    IncidentStateClass,
    IncidentStatusClass,
    IncidentTypeClass,
    StringMapClass,
    TagAssociationClass,
)
from tenacity import retry, stop_after_attempt, wait_exponential

from .config import settings
from .models import DataAsset, IncidentReport

logger = structlog.get_logger(__name__)


LINEAGE_QUERY = """
query GetLineage($urn: String!, $direction: LineageDirection!, $count: Int!, $start: Int!) {
  searchAcrossLineage(
    input: {
      urn: $urn
      direction: $direction
      count: $count
      start: $start
    }
  ) {
    searchResults {
      entity {
        urn
        type
        ... on Dataset {
          name
          platform {
            name
          }
          ownership {
            owners {
              owner {
                ... on CorpUser {
                  username
                }
              }
            }
          }
          globalTags {
            tags {
              tag {
                name
              }
            }
          }
        }
        ... on MLModel {
          name
          platform {
            name
          }
        }
        ... on Dashboard {
          dashboardId
          platform {
            name
          }
        }
        ... on Chart {
          chartId
          platform {
            name
          }
        }
      }
      degree
      paths {
        path {
          urn
          type
        }
      }
    }
    total
  }
}
"""

SCHEMA_HISTORY_QUERY = """
query GetSchemaHistory($urn: String!) {
  dataset(urn: $urn) {
    schemaMetadata {
      version
      fields {
        fieldPath
        type
        nativeDataType
        nullable
        description
      }
      primaryKeys
      created {
        time
        actor
      }
      lastModified {
        time
        actor
      }
    }
    editableSchemaMetadata {
      editableSchemaFieldInfo {
        fieldPath
        description
        globalTags {
          tags {
            tag {
              name
            }
          }
        }
      }
    }
  }
}
"""

ASSERTIONS_QUERY = """
query GetAssertions($urn: String!) {
  dataset(urn: $urn) {
    assertions(start: 0, count: 50) {
      assertions {
        urn
        info {
          type
          description
          lastUpdated {
            time
          }
          ... on FreshnessAssertionInfo {
            schedule {
              type
              cronSchedule {
                cron
              }
            }
          }
          ... on VolumeAssertionInfo {
            operator
            parameters {
              value {
                value
              }
            }
          }
          ... on SqlAssertionInfo {
            statement
            operator
          }
        }
        runEvents(limit: 5) {
          total
          failed
          runEvents {
            timestampMillis
            status
            result {
              type
              nativeResults {
                key
                value
              }
            }
          }
        }
      }
    }
  }
}
"""

ML_MODEL_LINEAGE_QUERY = """
query GetMLModelLineage($urn: String!) {
  mlModel(urn: $urn) {
    name
    platform {
      name
    }
    properties {
      description
      date
      version {
        versionTag
      }
    }
    featureTableLineage {
      featureTables {
        urn
        name
        platform {
          name
        }
        mlPrimaryKeys {
          name
        }
        mlFeatures {
          name
          dataType
        }
      }
    }
    trainingJobs {
      trainings {
        urn
        name
      }
    }
    deployments {
      deployments {
        urn
        name
        platform {
          name
        }
        version {
          versionTag
        }
      }
    }
  }
}
"""


class DataHubClient:
    """
    Full-featured DataHub client for DataSheriff.

    Provides:
    - Lineage traversal (upstream + downstream, multi-hop)
    - Schema history and drift detection
    - Quality assertion status
    - ML model lineage (training data → features → models → deployments)
    - Incident creation and management
    - Metadata write-back (tags, docs, custom properties)
    """

    def __init__(self):
        self._graph: Optional[DataHubGraph] = None
        self._emitter: Optional[DatahubRestEmitter] = None
        self._connected = False

    def _get_graph(self) -> DataHubGraph:
        if not self._graph:
            config = DataHubGraphConfig(
                server=settings.datahub_gms_url,
                token=settings.datahub_token if settings.datahub_token != "your_datahub_token_here" else None,
            )
            self._graph = DataHubGraph(config)
            self._connected = True
            logger.info("datahub_client.connected", gms_url=settings.datahub_gms_url)
        return self._graph

    def _get_emitter(self) -> DatahubRestEmitter:
        if not self._emitter:
            token = settings.datahub_token if settings.datahub_token != "your_datahub_token_here" else None
            self._emitter = DatahubRestEmitter(
                gms_server=settings.datahub_gms_url,
                token=token,
            )
        return self._emitter

    def is_connected(self) -> bool:
        try:
            graph = self._get_graph()
            graph.test_connection()
            return True
        except Exception:
            return False

    # ──────────────────────────────────────────────
    # Asset Info
    # ──────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_asset_info(self, urn: str) -> Optional[DataAsset]:
        """Retrieve rich asset information for a given URN."""
        try:
            graph = self._get_graph()
            result = graph.execute_graphql(
                query="""
                query GetAsset($urn: String!) {
                  entity(urn: $urn) {
                    urn
                    type
                    ... on Dataset {
                      name
                      platform { name }
                      ownership {
                        owners { owner { ... on CorpUser { username } } }
                      }
                      globalTags { tags { tag { name } } }
                    }
                    ... on MLModel {
                      name
                      platform { name }
                    }
                    ... on Dashboard {
                      dashboardId
                      platform { name }
                    }
                  }
                }
                """,
                variables={"urn": urn},
            )
            entity = result.get("entity")
            if not entity:
                return self._parse_urn_to_asset(urn)

            name = (
                entity.get("name")
                or entity.get("dashboardId")
                or urn.split(",")[-1].rstrip(")")
            )
            platform = entity.get("platform", {}).get("name", "unknown")
            owners = [
                o["owner"]["username"]
                for o in (entity.get("ownership") or {}).get("owners", [])
                if o.get("owner", {}).get("username")
            ]
            tags = [
                t["tag"]["name"]
                for t in (entity.get("globalTags") or {}).get("tags", [])
                if t.get("tag", {}).get("name")
            ]
            return DataAsset(
                urn=urn,
                name=name,
                platform=platform,
                type=entity.get("type", "DATASET").lower(),
                owners=owners,
                tags=tags,
            )
        except Exception as e:
            logger.warning("datahub_client.get_asset_info.failed", urn=urn, error=str(e))
            return self._parse_urn_to_asset(urn)

    def _parse_urn_to_asset(self, urn: str) -> DataAsset:
        """Fallback: parse basic info from URN string."""
        parts = urn.split(":")
        try:
            # e.g. urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD)
            inner = urn.split("(")[-1].rstrip(")")
            segments = inner.split(",")
            platform = segments[0].split(":")[-1] if segments else "unknown"
            name = segments[1] if len(segments) > 1 else urn
        except Exception:
            platform = "unknown"
            name = urn
        entity_type = "mlmodel" if "mlModel" in urn else "dashboard" if "dashboard" in urn else "dataset"
        return DataAsset(urn=urn, name=name, platform=platform, type=entity_type)

    # ──────────────────────────────────────────────
    # Lineage
    # ──────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_lineage(
        self,
        urn: str,
        direction: str = "DOWNSTREAM",
        depth: int = 3,
        count: int = 100,
    ) -> List[DataAsset]:
        """
        Get upstream or downstream lineage for an asset.

        Args:
            urn: DataHub URN of the asset
            direction: 'UPSTREAM' or 'DOWNSTREAM'
            depth: Maximum hop depth
            count: Maximum results per page

        Returns:
            List of DataAsset objects in the lineage path
        """
        try:
            graph = self._get_graph()
            result = graph.execute_graphql(
                query=LINEAGE_QUERY,
                variables={
                    "urn": urn,
                    "direction": direction.upper(),
                    "count": count,
                    "start": 0,
                },
            )

            search_results = (
                result.get("searchAcrossLineage", {}).get("searchResults", [])
            )
            assets = []
            for item in search_results:
                entity = item.get("entity", {})
                if not entity:
                    continue
                entity_urn = entity.get("urn", "")
                if not entity_urn or entity_urn == urn:
                    continue

                name = (
                    entity.get("name")
                    or entity.get("dashboardId")
                    or entity.get("chartId")
                    or entity_urn.split(",")[-1].rstrip(")")
                )
                platform = entity.get("platform", {}).get("name", "unknown")
                entity_type = entity.get("type", "DATASET").lower()
                owners = [
                    o["owner"]["username"]
                    for o in (entity.get("ownership") or {}).get("owners", [])
                    if o.get("owner", {}).get("username")
                ]
                tags = [
                    t["tag"]["name"]
                    for t in (entity.get("globalTags") or {}).get("tags", [])
                    if t.get("tag", {}).get("name")
                ]
                assets.append(
                    DataAsset(
                        urn=entity_urn,
                        name=name,
                        platform=platform,
                        type=entity_type,
                        owners=owners,
                        tags=tags,
                    )
                )

            logger.info(
                "datahub_client.lineage.fetched",
                urn=urn,
                direction=direction,
                count=len(assets),
            )
            return assets

        except Exception as e:
            logger.error("datahub_client.lineage.failed", urn=urn, direction=direction, error=str(e))
            return []

    # ──────────────────────────────────────────────
    # Schema History
    # ──────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_schema(self, urn: str) -> Dict[str, Any]:
        """Get current schema metadata for a dataset."""
        try:
            graph = self._get_graph()
            result = graph.execute_graphql(
                query=SCHEMA_HISTORY_QUERY,
                variables={"urn": urn},
            )
            dataset = result.get("dataset", {})
            schema = dataset.get("schemaMetadata") or {}
            return {
                "version": schema.get("version", 0),
                "fields": schema.get("fields", []),
                "primary_keys": schema.get("primaryKeys", []),
                "last_modified": schema.get("lastModified", {}),
            }
        except Exception as e:
            logger.error("datahub_client.schema.failed", urn=urn, error=str(e))
            return {"version": 0, "fields": [], "primary_keys": []}

    def compare_schemas(
        self, current_schema: Dict, previous_schema: Dict
    ) -> List[Dict[str, Any]]:
        """
        Compare two schemas and return a list of detected changes.

        Returns list of dicts: {type, field, old_value, new_value, severity}
        """
        changes = []
        current_fields = {f["fieldPath"]: f for f in current_schema.get("fields", [])}
        prev_fields = {f["fieldPath"]: f for f in previous_schema.get("fields", [])}

        # Dropped columns
        for field_path in prev_fields:
            if field_path not in current_fields:
                changes.append({
                    "type": "column_dropped",
                    "field": field_path,
                    "old_value": prev_fields[field_path].get("type"),
                    "new_value": None,
                    "severity": "critical",
                })

        # New columns and type changes
        for field_path, field in current_fields.items():
            if field_path not in prev_fields:
                changes.append({
                    "type": "column_added",
                    "field": field_path,
                    "old_value": None,
                    "new_value": field.get("type"),
                    "severity": "low",
                })
            else:
                prev = prev_fields[field_path]
                if field.get("type") != prev.get("type"):
                    changes.append({
                        "type": "type_changed",
                        "field": field_path,
                        "old_value": prev.get("type"),
                        "new_value": field.get("type"),
                        "severity": "high",
                    })
                if not field.get("nullable", True) and prev.get("nullable", True):
                    changes.append({
                        "type": "nullable_changed",
                        "field": field_path,
                        "old_value": "nullable",
                        "new_value": "not_null",
                        "severity": "high",
                    })

        logger.info("datahub_client.schema.compared", changes_count=len(changes))
        return changes

    # ──────────────────────────────────────────────
    # Quality Assertions
    # ──────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_assertions(self, urn: str) -> List[Dict[str, Any]]:
        """Fetch quality assertions and their latest run results."""
        try:
            graph = self._get_graph()
            result = graph.execute_graphql(
                query=ASSERTIONS_QUERY,
                variables={"urn": urn},
            )
            assertions_data = (
                result.get("dataset", {})
                .get("assertions", {})
                .get("assertions", [])
            )
            assertions = []
            for a in assertions_data:
                run_events = a.get("runEvents", {}).get("runEvents", [])
                latest_run = run_events[0] if run_events else {}
                assertions.append({
                    "urn": a.get("urn"),
                    "type": (a.get("info") or {}).get("type"),
                    "description": (a.get("info") or {}).get("description"),
                    "status": (latest_run.get("result") or {}).get("type", "UNKNOWN"),
                    "last_run": latest_run.get("timestampMillis"),
                    "failed": latest_run.get("status") == "FAILURE",
                })
            return assertions
        except Exception as e:
            logger.error("datahub_client.assertions.failed", urn=urn, error=str(e))
            return []

    def get_failed_assertions(self) -> List[Dict[str, Any]]:
        """
        Search for all datasets with recently failed assertions.
        Used by the Watchdog to detect incidents.
        """
        try:
            graph = self._get_graph()
            result = graph.execute_graphql(
                query="""
                query FailedAssertions {
                  searchAcrossEntities(
                    input: {
                      types: [DATASET]
                      query: "*"
                      count: 50
                      filters: [{field: "hasActiveIncidents", value: "true"}]
                    }
                  ) {
                    searchResults {
                      entity {
                        urn
                        type
                        ... on Dataset {
                          name
                          platform { name }
                        }
                      }
                    }
                  }
                }
                """,
                variables={},
            )
            results = (
                result.get("searchAcrossEntities", {}).get("searchResults", [])
            )
            failed = []
            for r in results:
                entity = r.get("entity", {})
                assertions = self.get_assertions(entity.get("urn", ""))
                failed_assertions = [a for a in assertions if a.get("failed")]
                if failed_assertions:
                    failed.append({
                        "urn": entity.get("urn"),
                        "name": entity.get("name"),
                        "platform": entity.get("platform", {}).get("name"),
                        "failed_assertions": failed_assertions,
                    })
            return failed
        except Exception as e:
            logger.error("datahub_client.failed_assertions.failed", error=str(e))
            return []

    # ──────────────────────────────────────────────
    # ML Lineage
    # ──────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_ml_models_from_dataset(self, dataset_urn: str) -> List[Dict[str, Any]]:
        """
        Find all ML models that depend (directly or indirectly) on a given dataset.
        Traverses: dataset → feature tables → ML models → deployments.
        """
        try:
            graph = self._get_graph()
            # First get all downstream lineage to find ML models
            downstream = self.get_lineage(dataset_urn, direction="DOWNSTREAM", depth=5)
            ml_models = [a for a in downstream if a.type in ("mlmodel", "mlfeaturetable")]

            enriched = []
            for model_asset in ml_models:
                model_urn = model_asset.urn
                if "mlModel" not in model_urn:
                    continue
                try:
                    result = graph.execute_graphql(
                        query=ML_MODEL_LINEAGE_QUERY,
                        variables={"urn": model_urn},
                    )
                    ml_data = result.get("mlModel", {})
                    deployments = [
                        d["urn"]
                        for d in (ml_data.get("deployments") or {}).get("deployments", [])
                    ]
                    enriched.append({
                        "urn": model_urn,
                        "name": model_asset.name,
                        "platform": model_asset.platform,
                        "in_production": len(deployments) > 0,
                        "deployment_urns": deployments,
                        "properties": (ml_data.get("properties") or {}),
                    })
                except Exception:
                    enriched.append({
                        "urn": model_urn,
                        "name": model_asset.name,
                        "platform": model_asset.platform,
                        "in_production": False,
                        "deployment_urns": [],
                    })

            return enriched
        except Exception as e:
            logger.error("datahub_client.ml_models.failed", dataset_urn=dataset_urn, error=str(e))
            return []

    # ──────────────────────────────────────────────
    # Incident Management (Write-Back)
    # ──────────────────────────────────────────────

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def create_incident(self, incident: IncidentReport) -> str:
        """
        Create a DataHub Incident entity and link it to the affected asset.

        Returns the incident URN.
        """
        try:
            emitter = self._get_emitter()
            incident_urn = f"urn:li:incident:{incident.id}"
            now_ms = int(datetime.utcnow().timestamp() * 1000)

            audit_stamp = AuditStampClass(
                time=now_ms,
                actor="urn:li:corpuser:datasheriff",
            )

            info = IncidentInfoClass(
                type=IncidentTypeClass.OPERATIONAL,
                title=incident.title,
                description=f"**Root Cause:** {incident.root_cause or 'Under investigation'}\n\n"
                            f"**Affected Assets:** {incident.blast_radius.total_affected_count}\n\n"
                            f"**Detected by:** DataSheriff Autonomous Incident Commander",
                severity=self._severity_to_int(incident.severity.value),
                source=IncidentSourceInfoClass(
                    type=IncidentSourceTypeClass.CUSTOM,
                    sourceUrn="urn:li:corpApp:datasheriff",
                ),
                entities=[incident.epicenter],
                status=IncidentStatusClass(
                    state=IncidentStateClass.ACTIVE,
                    lastUpdated=audit_stamp,
                    message="Automatically detected and investigated by DataSheriff",
                ),
                created=audit_stamp,
                lastUpdated=audit_stamp,
            )

            mcp = MetadataChangeProposalWrapper(
                entityType="incident",
                changeType=ChangeTypeClass.UPSERT,
                entityUrn=incident_urn,
                aspect=info,
            )
            emitter.emit(mcp)
            logger.info("datahub_client.incident.created", incident_urn=incident_urn)
            return incident_urn

        except Exception as e:
            logger.error("datahub_client.incident.create_failed", error=str(e))
            return f"urn:li:incident:{incident.id}"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def add_tag(self, entity_urn: str, tag_name: str) -> None:
        """Add a tag to a DataHub entity, preserving existing tags."""
        try:
            graph = self._get_graph()
            tag_urn = make_tag_urn(tag_name)

            current_tags: Optional[GlobalTagsClass] = graph.get_aspect(
                entity_urn=entity_urn,
                aspect_type=GlobalTagsClass,
            )
            tags_list = list(current_tags.tags) if current_tags else []

            if not any(t.tag == tag_urn for t in tags_list):
                tags_list.append(TagAssociationClass(tag=tag_urn))
                new_tags = GlobalTagsClass(tags=tags_list)
                entity_type = "dataset" if "dataset" in entity_urn else "mlModel"
                mcp = MetadataChangeProposalWrapper(
                    entityType=entity_type,
                    changeType=ChangeTypeClass.UPSERT,
                    entityUrn=entity_urn,
                    aspect=new_tags,
                )
                self._get_emitter().emit(mcp)
                logger.info("datahub_client.tag.added", urn=entity_urn, tag=tag_name)

        except Exception as e:
            logger.error("datahub_client.tag.failed", urn=entity_urn, tag=tag_name, error=str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def update_documentation(self, entity_urn: str, description: str) -> None:
        """Append to or update the description/documentation of a DataHub entity."""
        try:
            mcp = MetadataChangeProposalWrapper(
                entityType="dataset",
                changeType=ChangeTypeClass.UPSERT,
                entityUrn=entity_urn,
                aspect=EditableDatasetPropertiesClass(description=description),
            )
            self._get_emitter().emit(mcp)
            logger.info("datahub_client.docs.updated", urn=entity_urn)
        except Exception as e:
            logger.error("datahub_client.docs.failed", urn=entity_urn, error=str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def set_custom_properties(self, entity_urn: str, properties: Dict[str, str]) -> None:
        """Set custom properties on a DataHub dataset entity."""
        try:
            mcp = MetadataChangeProposalWrapper(
                entityType="dataset",
                changeType=ChangeTypeClass.UPSERT,
                entityUrn=entity_urn,
                aspect=DatasetPropertiesClass(customProperties=properties),
            )
            self._get_emitter().emit(mcp)
            logger.info("datahub_client.properties.set", urn=entity_urn, keys=list(properties.keys()))
        except Exception as e:
            logger.error("datahub_client.properties.failed", urn=entity_urn, error=str(e))

    # ──────────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────────

    def _severity_to_int(self, severity: str) -> int:
        mapping = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        return mapping.get(severity.lower(), 2)


# Module-level singleton
datahub_client = DataHubClient()
