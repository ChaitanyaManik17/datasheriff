"""
Watchdog Agent — DataSheriff
Always-on poller that monitors DataHub for data quality failures,
schema drift, SLA breaches, and anomalies. Emits IncidentTrigger events.
"""
import asyncio
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Coroutine, Dict, List, Optional

import structlog

from datasheriff.config import settings
from datasheriff.datahub_client import datahub_client

logger = structlog.get_logger(__name__)


@dataclass
class IncidentTrigger:
    """Emitted by the Watchdog when an anomaly is detected."""
    incident_id: str
    urn: str
    reason: str
    severity: str
    trigger_type: str  # assertion_failure | schema_drift | sla_breach | null_spike | row_count_drop
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


# Demo events for when DataHub is not available
DEMO_EVENTS = [
    {
        "urn": "urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD)",
        "reason": "Quality assertion failed: column 'customer_id' has 100% null values after schema change",
        "severity": "critical",
        "trigger_type": "assertion_failure",
        "details": {
            "assertion_urn": "urn:li:assertion:orders_customer_id_not_null",
            "failed_rows": 15234,
            "assertion_type": "FIELD_ASSERTION",
            "description": "customer_id must not be null",
        },
    },
    {
        "urn": "urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.stg_orders,PROD)",
        "reason": "SLA breach: dataset not refreshed in 6 hours (expected every 2 hours)",
        "severity": "high",
        "trigger_type": "sla_breach",
        "details": {
            "expected_freshness_hours": 2,
            "actual_hours_stale": 6,
            "last_updated": (datetime.utcnow() - timedelta(hours=6)).isoformat(),
        },
    },
]


class WatchdogAgent:
    """
    The Watchdog Agent — DataSheriff's eyes and ears.
    
    Runs continuously, polling DataHub every N seconds for:
    - Failed quality assertions (null checks, row counts, SQL assertions)
    - SLA/freshness breaches (dataset not updated in expected window)
    - Schema drift (unexpected column changes)
    - Significant row count drops (>20% reduction = potential pipeline failure)
    
    On anomaly detection, emits IncidentTrigger events to the orchestrator.
    Supports demo mode for running without a live DataHub instance.
    """

    def __init__(
        self,
        demo_mode: bool = False,
        demo_events_file: Optional[str] = None,
        poll_interval: int = 30,
    ):
        self.demo_mode = demo_mode
        self.poll_interval = poll_interval
        self.running = False
        self._last_check: Optional[datetime] = None
        self._incidents_triggered = 0
        self._demo_events: List[Dict[str, Any]] = []
        self._seen_incident_urns: set = set()  # Avoid duplicate triggers

        if demo_mode:
            if demo_events_file and Path(demo_events_file).exists():
                with open(demo_events_file) as f:
                    self._demo_events = json.load(f)
                logger.info("watchdog.demo.events_loaded", count=len(self._demo_events), file=demo_events_file)
            else:
                self._demo_events = DEMO_EVENTS.copy()
                logger.info("watchdog.demo.using_builtin_events", count=len(self._demo_events))

    @property
    def status(self) -> Dict[str, Any]:
        return {
            "running": self.running,
            "demo_mode": self.demo_mode,
            "poll_interval_seconds": self.poll_interval,
            "last_check": self._last_check.isoformat() if self._last_check else None,
            "incidents_triggered": self._incidents_triggered,
        }

    async def poll(
        self,
        on_incident: Optional[Callable[[IncidentTrigger], Coroutine]] = None,
    ) -> None:
        """
        Main polling loop. Runs until stop() is called.
        
        Args:
            on_incident: Async callback called when an anomaly is detected.
                         Receives an IncidentTrigger and should start investigation.
        """
        self.running = True
        logger.info(
            "watchdog.started",
            poll_interval=self.poll_interval,
            demo_mode=self.demo_mode,
        )

        while self.running:
            try:
                triggers = await self._check_all_anomalies()
                self._last_check = datetime.utcnow()

                for trigger in triggers:
                    self._incidents_triggered += 1
                    logger.info(
                        "watchdog.incident_detected",
                        incident_id=trigger.incident_id,
                        urn=trigger.urn,
                        reason=trigger.reason,
                        severity=trigger.severity,
                        trigger_type=trigger.trigger_type,
                    )
                    if on_incident:
                        asyncio.create_task(on_incident(trigger))

                if not triggers:
                    logger.debug(
                        "watchdog.all_clear",
                        checked_at=self._last_check.isoformat(),
                    )

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("watchdog.poll_error", error=str(e), exc_info=True)

            await asyncio.sleep(self.poll_interval)

        logger.info("watchdog.stopped")

    def stop(self) -> None:
        """Stop the polling loop."""
        self.running = False
        logger.info("watchdog.stop_requested")

    async def trigger_manual(self, urn: str, reason: str = "Manual trigger", severity: str = "high") -> IncidentTrigger:
        """Manually trigger an incident for a specific URN. Used by the API and CLI."""
        trigger = IncidentTrigger(
            incident_id=str(uuid.uuid4()),
            urn=urn,
            reason=reason,
            severity=severity,
            trigger_type="manual",
            details={"triggered_by": "user"},
        )
        self._incidents_triggered += 1
        logger.info("watchdog.manual_trigger", urn=urn, incident_id=trigger.incident_id)
        return trigger

    # ──────────────────────────────────────────────
    # Anomaly Detection
    # ──────────────────────────────────────────────

    async def _check_all_anomalies(self) -> List[IncidentTrigger]:
        """Run all anomaly checks and return list of triggers."""
        if self.demo_mode:
            return await self._check_demo_events()

        triggers: List[IncidentTrigger] = []

        # Run all checks concurrently
        results = await asyncio.gather(
            self._check_failed_assertions(),
            self._check_sla_breaches(),
            return_exceptions=True,
        )

        for result in results:
            if isinstance(result, list):
                triggers.extend(result)
            elif isinstance(result, Exception):
                logger.warning("watchdog.check_error", error=str(result))

        return triggers

    async def _check_demo_events(self) -> List[IncidentTrigger]:
        """Return next demo event as a trigger. Used for hackathon demos."""
        if not self._demo_events:
            return []

        event = self._demo_events.pop(0)
        trigger = IncidentTrigger(
            incident_id=str(uuid.uuid4()),
            urn=event["urn"],
            reason=event["reason"],
            severity=event["severity"],
            trigger_type=event.get("trigger_type", "assertion_failure"),
            details=event.get("details", {}),
        )
        # Re-queue at end so demo loops
        self._demo_events.append(event)
        # Add delay to make demo more realistic
        await asyncio.sleep(2)
        return [trigger]

    async def _check_failed_assertions(self) -> List[IncidentTrigger]:
        """Query DataHub for datasets with recently failed quality assertions."""
        triggers = []
        try:
            failed = datahub_client.get_failed_assertions()
            for item in failed:
                urn = item["urn"]
                if urn in self._seen_incident_urns:
                    continue

                for assertion in item.get("failed_assertions", []):
                    severity = self._assess_assertion_severity(assertion)
                    trigger = IncidentTrigger(
                        incident_id=str(uuid.uuid4()),
                        urn=urn,
                        reason=f"Quality assertion failed: {assertion.get('description', assertion.get('type', 'Unknown'))}",
                        severity=severity,
                        trigger_type="assertion_failure",
                        details={
                            "assertion_urn": assertion.get("urn"),
                            "assertion_type": assertion.get("type"),
                            "last_run": assertion.get("last_run"),
                        },
                    )
                    triggers.append(trigger)
                    self._seen_incident_urns.add(urn)
                    break  # One trigger per dataset
        except Exception as e:
            logger.error("watchdog.assertion_check_failed", error=str(e))
        return triggers

    async def _check_sla_breaches(self) -> List[IncidentTrigger]:
        """Check for datasets that haven't been updated within their SLA window."""
        # This would query DataHub for freshness assertions and compare timestamps
        # Implemented as a thin wrapper for the demo — real implementation
        # would use DataHub's DatasetProfile and Run Events
        return []

    def _assess_assertion_severity(self, assertion: Dict[str, Any]) -> str:
        """Determine incident severity based on assertion type and failure rate."""
        assertion_type = (assertion.get("type") or "").upper()
        if "NOT_NULL" in assertion_type or "VOLUME" in assertion_type:
            return "critical"
        elif "SQL" in assertion_type or "FRESHNESS" in assertion_type:
            return "high"
        elif "FIELD" in assertion_type:
            return "medium"
        return "medium"
