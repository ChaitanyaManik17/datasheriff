# Blast Radius Analysis

1. Start from the root cause asset URN.
2. Traverse downstream lineage up to 3 degrees of separation.
3. Categorize impacted assets into:
   - Datasets/Tables
   - BI Dashboards/Charts
   - ML Models/Features
4. Summarize the severity based on the highest priority downstream asset.
