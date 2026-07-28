---
name: datahub-incident-triage
description: Autonomous incident triage skill for DataHub. Investigates data quality failures, traces lineage to find root cause, assesses ML model impact, and generates fix artifacts.
version: 1.0.0
author: DataSheriff
license: Apache-2.0
---

# DataHub Incident Triage Skill

## Overview
The DataHub Incident Triage skill allows AI agents to automatically respond to data quality alerts. It leverages metadata from DataHub to trace lineage, find root causes for anomalies, map out the blast radius of downstream impacts, and suggest code changes to fix the issue.

## When to Use
- When a data quality test (e.g., dbt test, Great Expectations) fails.
- When there's an unexpected schema change in an upstream dataset.
- When downstream consumers report data anomalies.

## Workflow
1. **Detect**: Listen for assertion failures or schema changes.
2. **Investigate**: Traverse lineage to identify where the failure originated.
3. **Assess**: Calculate downstream blast radius (BI dashboards, ML models).
4. **Fix**: Generate pull requests or data patching scripts.
5. **Write-back**: Update DataHub incident status and annotate impacted entities.

## Tools Required
- `search_entities`: Find datasets and assertions.
- `get_lineage`: Trace upstream and downstream dependencies.
- `get_schema`: Analyze column-level changes.
- `update_incident`: Manage incident state.

## Example Prompts
- "Investigate the recent failure on the `orders` dataset."
- "What is the blast radius of the schema change in `raw_customers`?"
- "Generate a fix for the failing freshness assertion on `stg_payments`."
- "Trace the lineage of the `revenue_forecast` model to find the missing feature."
- "Resolve the incident `inc-1234` as false positive."

## Output Format
Returns a structured JSON incident report containing root cause analysis, impacted entities list, and suggested remediation steps.
