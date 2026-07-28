import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class SlackNotifier:
    def __init__(self):
        self.token = os.environ.get("SLACK_BOT_TOKEN")
        if not self.token:
            logger.warning("SLACK_BOT_TOKEN not found. Slack notifications will only be logged.")

    def _send(self, blocks: list) -> None:
        if not self.token:
            logger.info(f"Would send Slack message: {blocks}")
            return
        # Implementation to send via Slack SDK would go here
        pass

    def send_incident_detected(self, incident: dict) -> None:
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🚨 Data Incident Detected",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Incident ID:* {incident.get('id')}\n*Asset:* `{incident.get('urn')}`\nDataSheriff is investigating."
                }
            }
        ]
        self._send(blocks)

    def send_blast_radius_mapped(self, incident: dict, blast_radius: dict) -> None:
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"💥 *Blast Radius Mapped* for Incident `{incident.get('id')}`\nImpacted assets: {len(blast_radius.get('impacted_assets', []))}"
                }
            }
        ]
        self._send(blocks)

    def send_pr_created(self, incident: dict, pr_url: str) -> None:
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"✅ *Auto-fix PR Created* for Incident `{incident.get('id')}`\nReview PR here: {pr_url}"
                }
            }
        ]
        self._send(blocks)

    def send_incident_resolved(self, incident: dict) -> None:
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"🎉 *Incident Resolved:* `{incident.get('id')}`\nData quality restored."
                }
            }
        ]
        self._send(blocks)
