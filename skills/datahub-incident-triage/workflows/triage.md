# Incident Triage Workflow

1. Receive the failing asset URN.
2. Fetch the latest test results and schema for the asset.
3. Compare the current schema against the last known good state.
4. If schema changed, check upstream dependencies for matching changes.
5. Identify the earliest node in the lineage graph where the failure or change occurred.
6. Record findings as the root cause.
