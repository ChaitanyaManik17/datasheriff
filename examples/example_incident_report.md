# DataSheriff Incident Report
# Incident ID: INC-a3f2b891-2026-07-28
# Generated: 2026-07-28 16:02:00 UTC
# Status: RESOLVED (autonomous)

---

## 🚨 Incident Summary

| Field | Value |
|---|---|
| **Incident ID** | `INC-a3f2b891` |
| **Severity** | 🔴 CRITICAL |
| **Status** | ✅ RESOLVED |
| **Epicenter** | `urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD)` |
| **Root Cause** | Column rename: `customer_id` → `user_id` |
| **Detection Time** | 2026-07-28 15:58:02 UTC |
| **Resolution Time** | 2026-07-28 16:01:47 UTC |
| **Time to Fix** | **3 minutes 45 seconds** (fully autonomous) |
| **Fix PR** | https://github.com/example-org/data-platform/pull/847 |
| **DataHub Incident** | `urn:li:incident:INC-a3f2b891` |

---

## 📡 Trigger

**Watchdog Agent** detected a failed quality assertion at 15:58:02 UTC:

```
Assertion: orders_customer_id_not_null
Type: FIELD_ASSERTION  
Status: FAILURE
Failed Rows: 15,234 / 15,234 (100%)
Description: customer_id must not be null
```

**Why it failed:** The upstream source table `jaffle_shop.orders` had its `customer_id` 
column renamed to `user_id` during a migration. The dbt model was reading `customer_id`
which no longer existed, causing all rows to return NULL.

---

## 🔍 Blast Radius (Lineage Detective)

**47 total assets affected** across the data stack:

### Datasets (38 affected)
| Asset | Platform | Owners | Risk |
|---|---|---|---|
| `stg_orders` | dbt | @data-team | 🔴 Critical |
| `fct_orders` | dbt | @analytics | 🔴 Critical |
| `revenue_metrics` | dbt | @finance-data | 🔴 Critical |
| `customer_ltv` | dbt | @growth | 🔴 Critical |
| `orders_daily_agg` | Snowflake | @data-platform | 🟠 High |
| `customer_360` | Snowflake | @marketing | 🟠 High |
| *(+32 more datasets)* | | | |

### Dashboards (6 affected)
| Dashboard | Platform | Owner |
|---|---|---|
| Revenue Overview (Q3) | Looker | @finance |
| Daily Orders Tracker | Tableau | @operations |
| Customer Cohort Analysis | Looker | @growth |
| *(+3 more dashboards)* | | |

### ML Models at Risk (3 — see ML Impact section)

---

## 🔬 Schema Changes (Schema Inspector)

**1 breaking change detected:**

| Type | Field | Old Value | New Value | Severity |
|---|---|---|---|---|
| `column_renamed` | `customer_id` | `VARCHAR(255) NOT NULL` | Field no longer exists | 🔴 CRITICAL |

**Schema change history:** The column was renamed in source commit `abc1234f` deployed at 15:45 UTC.
The dbt model had not been updated to reflect this change.

**Cross-reference with dbt models:**
- `models/staging/stg_orders.sql` — references `customer_id` directly (BROKEN)
- `models/marts/fct_orders.sql` — inherits from `stg_orders` (BROKEN)
- `models/marts/revenue_metrics.sql` — inherits from `fct_orders` (BROKEN)

---

## 🤖 ML Models at Risk (ML Impact Assessor)

### revenue_forecast_model_v3 — 🔴 CRITICAL RISK
| Property | Value |
|---|---|
| Deployment | Production (serving live traffic) |
| Training Data | `customer_ltv` (BROKEN) |
| Feature: `customer_order_count` | Derived from `orders.customer_id` |
| Last Training | 2026-07-21 |
| Risk | Null features will cause model to use fallback values → revenue predictions ±40% off |

### churn_prediction_model_v2 — 🟠 HIGH RISK
| Property | Value |
|---|---|
| Deployment | Production |
| Training Data | `fct_orders` (BROKEN) |
| Feature: `days_since_last_order` | Derived from `orders.customer_id` join |
| Risk | Customer identification broken → incorrect churn scores |

### product_recommendation_model_v1 — 🟡 MEDIUM RISK
| Property | Value |
|---|---|
| Deployment | Staging |
| Risk | Not yet in production, but training pipeline would fail |

---

## 🔧 Fix Artifacts (Fix Synthesizer)

### Artifact 1: dbt Model Fix
**File:** `models/staging/stg_orders.sql`  
**Change:** Added alias `user_id AS customer_id` for backward compatibility  
**See:** [`example_dbt_fix.sql`](./example_dbt_fix.sql)

### Artifact 2: dbt Schema YAML Update
**File:** `models/staging/stg_orders.yml`  
**Change:** Updated column definition from `customer_id` to reflect new source column

### Artifact 3: Airflow Null Check Patch
**File:** `dags/orders_pipeline_datasheriff_patch.py`  
**Change:** Added SQL null check sensor before downstream tasks  
**See:** [`example_airflow_patch.py`](./example_airflow_patch.py)

### GitHub PR
**URL:** https://github.com/example-org/data-platform/pull/847  
**Branch:** `datasheriff/fix-a3f2b891`  
**Labels:** `datasheriff`, `data-incident`, `auto-generated`  
**See:** [`example_github_pr_description.md`](./example_github_pr_description.md)

---

## 💾 Knowledge Written Back to DataHub (Knowledge Crystallizer)

The following was written back to DataHub to create **institutional memory**:

| Action | Details |
|---|---|
| ✅ Incident entity created | `urn:li:incident:INC-a3f2b891` |
| ✅ Tag added to epicenter | `datasheriff-incident-prone` |
| ✅ Tag added to epicenter | `datasheriff-failure-column-renamed` |
| ✅ Documentation updated | "Known Failure Modes" section added |
| ✅ Custom properties set | `last_incident_date`, `last_incident_cause`, `last_incident_pr` |
| ✅ 47 downstream assets tagged | `datasheriff-blast-radius` |

**Future agents querying `jaffle_shop.orders` will immediately see:**
- This asset has had an incident
- The failure mode was a column rename
- The fix PR is at github.com/...847
- 47 downstream assets were in the blast radius

**This is the institutional memory flywheel — DataHub gets smarter after every incident.**

---

## ⏱️ Agent Timeline

| Time (UTC) | Agent | Action | Duration |
|---|---|---|---|
| 15:58:02 | 🐕 Watchdog | Detected assertion failure | — |
| 15:58:02 | 🔍 Lineage Detective | Started blast radius mapping | — |
| 15:58:02 | 🔬 Schema Inspector | Started schema analysis | — |
| 15:58:24 | 🔍 Lineage Detective | Mapped 47 affected assets | 22s |
| 15:58:31 | 🔬 Schema Inspector | Identified column rename | 29s |
| 15:58:32 | 🤖 ML Impact Assessor | Assessed 3 ML models | 1s |
| 15:59:10 | 🔧 Fix Synthesizer | Generated 3 artifacts + PR | 38s |
| 16:01:47 | 💾 Knowledge Crystallizer | Wrote back to DataHub | 12s |
| **16:01:47** | **✅ RESOLVED** | **Total: 3m 45s** | |

*Zero human involvement required.*
