#!/bin/bash
# DataSheriff Demo - Simulate a Data Incident
# This script simulates a column rename in the 'orders' dbt model
# by updating the DataHub metadata to reflect a schema change
# and triggering a quality assertion failure

echo '🚨 Simulating data incident: orders.customer_id → orders.user_id column rename'

# Mocking DataHub REST API call to fail an assertion
curl -X POST -H "Content-Type: application/json" \
  http://localhost:8080/openapi/v2/entity/dataset/urn:li:dataset:\(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD\)/aspects \
  -d '{"aspect": {"name": "assertionRunEvent", "value": {"status": "FAILED", "timestamp": '$(date +%s%3N)'}}}' || echo "DataHub not reachable, skipping aspect update."

# Trigger DataSheriff Webhook
curl -X POST -H "Content-Type: application/json" \
  http://localhost:8000/api/incidents/trigger \
  -d '{"urn": "urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD)", "details": {"failure_reason": "Column customer_id not found"}}'

echo -e "\n✅ Incident triggered successfully!"
