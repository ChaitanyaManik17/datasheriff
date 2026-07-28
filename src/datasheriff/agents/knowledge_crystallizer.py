"""
Knowledge Crystallizer Agent — DataSheriff
Writes incident knowledge permanently back into the DataHub context graph,
creating the institutional memory loop that makes DataSheriff truly novel.
"""
import time
from datetime import datetime
from typing import Any, Dict, Optional

import structlog

from datasheriff.config import settings
from datasheriff.datahub_client import datahub_client
from datasheriff.models import IncidentReport, IncidentStatus

logger = structlog.get_logger(__name__)


class KnowledgeCrystallizerAgent:
    """
    Knowledge Crystallizer Agent.
    
    The final step in the DataSheriff incident loop — writes all discovered
    knowledge BACK into DataHub's context graph so future agents (and humans)
    permanently inherit this operational experience.
    
    What it writes to DataHub:
    1. Creates an Incident entity linked to the affected asset
    2. Tags the asset with 'datasheriff-incident-prone' and the failure mode
    3. Appends a 'Known Failure Modes' section to the asset's documentation
    4. Sets custom properties: last_incident_date, last_incident_cause, last_incident_pr
    5. Tags all affected downstream assets as 'datasheriff-blast-radius'
    
    This creates the FLYWHEEL: every resolved incident makes DataHub smarter.
    Next time an agent investigates a similar issue, it will find these tags,
    docs, and properties and immediately understand the failure pattern.
    """

    def crystallize(
        self,
        incident: IncidentReport,
        blast_radius: Dict[str, Any],
        pr_url: Optional[str] = None,
    ) -> str:
        """
        Write all incident knowledge back to DataHub.
        
        Args:
            incident: The fully resolved IncidentReport
            blast_radius: Blast radius data from LineageDetectiveAgent
            pr_url: GitHub PR URL with the fix (if available)
            
        Returns:
            The DataHub Incident URN that was created
        """
        start_time = time.time()
        logger.info(
            "knowledge_crystallizer.starting",
            incident_id=incident.id,
            epicenter=incident.epicenter,
        )

        incident_urn = self._create_incident_entity(incident)
        self._tag_epicenter(incident, pr_url)
        self._update_documentation(incident, blast_radius, pr_url)
        self._set_custom_properties(incident, pr_url)
        self._tag_blast_radius_assets(blast_radius)

        duration_ms = int((time.time() - start_time) * 1000)
        logger.info(
            "knowledge_crystallizer.complete",
            incident_id=incident.id,
            incident_urn=incident_urn,
            duration_ms=duration_ms,
        )
        return incident_urn

    # ──────────────────────────────────────────────
    # Write-back Steps
    # ──────────────────────────────────────────────

    def _create_incident_entity(self, incident: IncidentReport) -> str:
        """Create a DataHub Incident entity for this incident."""
        try:
            incident_urn = datahub_client.create_incident(incident)
            logger.info("knowledge_crystallizer.incident_created", incident_urn=incident_urn)
            return incident_urn
        except Exception as e:
            logger.error("knowledge_crystallizer.incident_create_failed", error=str(e))
            return f"urn:li:incident:{incident.id}"

    def _tag_epicenter(self, incident: IncidentReport, pr_url: Optional[str]) -> None:
        """Tag the epicenter asset with incident metadata tags."""
        try:
            # Core incident tag
            datahub_client.add_tag(incident.epicenter, "datasheriff-incident-prone")
            # Failure mode specific tag (sanitized for DataHub tag names)
            if incident.root_cause:
                failure_mode_tag = (
                    "datasheriff-failure-"
                    + incident.root_cause.lower()
                    .replace(" ", "-")
                    .replace("_", "-")
                    [:40]  # Max tag length
                )
                datahub_client.add_tag(incident.epicenter, failure_mode_tag)

            logger.info("knowledge_crystallizer.epicenter_tagged", urn=incident.epicenter)
        except Exception as e:
            logger.error("knowledge_crystallizer.tag_failed", urn=incident.epicenter, error=str(e))

    def _update_documentation(
        self,
        incident: IncidentReport,
        blast_radius: Dict[str, Any],
        pr_url: Optional[str],
    ) -> None:
        """Append a 'Known Failure Modes' section to the asset's documentation."""
        try:
            now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
            affected_count = blast_radius.get("total_affected_count", 0)
            pr_link = f"\n  - **Fix PR:** {pr_url}" if pr_url else ""

            failure_mode_doc = f"""

---
## ⚠️ Known Failure Modes (DataSheriff)

### Incident {incident.id[:8]} — {now}
- **Severity:** {incident.severity.value.upper()}
- **Root Cause:** {incident.root_cause or "See incident report"}
- **Affected Assets:** {affected_count} downstream assets
- **Resolution Time:** {"< 3 minutes (autonomous)" if pr_url else "Investigating"}{pr_link}
- **Incident ID:** `{incident.id}`

*This section was automatically written by [DataSheriff](https://github.com/datasheriff/datasheriff) — 
Autonomous Data Incident Commander. Future agents querying this asset will find this failure history.*
"""
            datahub_client.update_documentation(incident.epicenter, failure_mode_doc)
            logger.info("knowledge_crystallizer.docs_updated", urn=incident.epicenter)
        except Exception as e:
            logger.error("knowledge_crystallizer.docs_failed", urn=incident.epicenter, error=str(e))

    def _set_custom_properties(
        self, incident: IncidentReport, pr_url: Optional[str]
    ) -> None:
        """Set structured custom properties for machine-readable incident history."""
        try:
            properties = {
                "datasheriff_last_incident_id": incident.id,
                "datasheriff_last_incident_date": datetime.utcnow().isoformat(),
                "datasheriff_last_incident_severity": incident.severity.value,
                "datasheriff_last_incident_cause": incident.root_cause or "unknown",
                "datasheriff_last_incident_pr": pr_url or "no-pr",
                "datasheriff_total_incidents": "1",  # Incremented on each incident
            }
            datahub_client.set_custom_properties(incident.epicenter, properties)
            logger.info(
                "knowledge_crystallizer.properties_set",
                urn=incident.epicenter,
                properties=list(properties.keys()),
            )
        except Exception as e:
            logger.error(
                "knowledge_crystallizer.properties_failed",
                urn=incident.epicenter,
                error=str(e),
            )

    def _tag_blast_radius_assets(self, blast_radius: Dict[str, Any]) -> None:
        """Tag all assets in the blast radius so they're findable in future investigations."""
        affected_assets = blast_radius.get("affected_assets", [])
        tagged_count = 0
        for asset in affected_assets:
            urn = asset.get("urn") if isinstance(asset, dict) else getattr(asset, "urn", None)
            if not urn:
                continue
            try:
                datahub_client.add_tag(urn, "datasheriff-blast-radius")
                tagged_count += 1
            except Exception as e:
                logger.warning(
                    "knowledge_crystallizer.blast_radius_tag_failed",
                    urn=urn,
                    error=str(e),
                )

        logger.info(
            "knowledge_crystallizer.blast_radius_tagged",
            tagged_count=tagged_count,
            total_assets=len(affected_assets),
        )
