export type IncidentSeverity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
export type IncidentStatus = 'OPEN' | 'IN_PROGRESS' | 'WAITING_APPROVAL' | 'RESOLVED';
export type AgentStatus = 'COMPLETED' | 'RUNNING' | 'QUEUED';

export interface SchemaChange {
  type: string;
  field: string;
  before: string;
  after: string;
}

export interface KnowledgeWrite {
  label: string;
  value: string;
  status: 'written' | 'pending';
}

export interface Incident {
  id: string;
  title: string;
  description: string;
  assetName: string;
  urn: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  detectedAt: string;
  rootCause: string;
  affectedAssets: number;
  mlModelsAtRisk: number;
  owner: string;
  datahubIncidentUrn?: string;
  schemaChanges: SchemaChange[];
  knowledgeWrites: KnowledgeWrite[];
}

export interface AgentStep {
  id: string;
  agentType: string;
  action: string;
  reasoning: string;
  durationMs: number;
  status: AgentStatus;
  source?: string;
}

export interface FixArtifact {
  id: string;
  type: 'dbt_fix' | 'schema_yml' | 'airflow_patch' | 'pr_description';
  title: string;
  language: 'sql' | 'yaml' | 'python' | 'markdown';
  content: string;
  prUrl?: string;
}

export interface BlastRadiusData {
  epicenter: string;
  downstream: string[];
  ml_models: { id: string; name: string; riskScore: number; impact: string }[];
}

const minutesAgo = (minutes: number) => new Date(Date.now() - minutes * 60_000).toISOString();

export const MOCK_INCIDENTS: Incident[] = [
  {
    id: 'inc-7f3a91c2',
    title: 'Customer key contract broken',
    description: "A source deployment renamed customer_id to account_id, breaking the orders model and every downstream consumer that still joins on customer_id.",
    assetName: 'jaffle_shop.orders',
    urn: 'urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.orders,PROD)',
    severity: 'CRITICAL',
    status: 'WAITING_APPROVAL',
    detectedAt: minutesAgo(4),
    rootCause: 'Upstream schema drift renamed customer_id to account_id without a compatibility alias.',
    affectedAssets: 47,
    mlModelsAtRisk: 2,
    owner: 'Revenue Data Platform',
    schemaChanges: [
      { type: 'column_renamed', field: 'customer_id', before: 'customer_id BIGINT', after: 'account_id BIGINT' },
    ],
    knowledgeWrites: [
      { label: 'Incident entity', value: 'linked to jaffle_shop.orders', status: 'pending' },
      { label: 'Failure-mode tag', value: 'datasheriff-failure-column-renamed', status: 'pending' },
      { label: 'Known Failure Modes', value: 'documentation section', status: 'pending' },
      { label: 'Blast-radius tags', value: '47 downstream assets', status: 'pending' },
      { label: 'Custom properties', value: 'cause, date, severity, fix PR', status: 'pending' },
    ],
  },
  {
    id: 'inc-01b841de',
    title: 'Orders freshness SLA missed',
    description: 'The hourly orders pipeline stopped six hours ago. DataSheriff traced the failure to an expired warehouse credential and generated a safe retry patch.',
    assetName: 'jaffle_shop.stg_orders',
    urn: 'urn:li:dataset:(urn:li:dataPlatform:dbt,jaffle_shop.stg_orders,PROD)',
    severity: 'HIGH',
    status: 'RESOLVED',
    detectedAt: minutesAgo(96),
    rootCause: 'The Airflow warehouse connection expired and blocked six scheduled dbt runs.',
    affectedAssets: 18,
    mlModelsAtRisk: 1,
    owner: 'Analytics Engineering',
    datahubIncidentUrn: 'urn:li:incident:datasheriff-inc-01b841de',
    schemaChanges: [],
    knowledgeWrites: [
      { label: 'Incident entity', value: 'urn:li:incident:datasheriff-inc-01b841de', status: 'written' },
      { label: 'Failure-mode tag', value: 'datasheriff-failure-sla-breach', status: 'written' },
      { label: 'Known Failure Modes', value: 'runbook and recovery notes', status: 'written' },
      { label: 'Blast-radius tags', value: '18 downstream assets', status: 'written' },
      { label: 'Custom properties', value: 'cause, date, severity, fix PR', status: 'written' },
    ],
  },
  {
    id: 'inc-b912aa0f',
    title: 'Revenue volume anomaly contained',
    description: 'A 38% row-count drop was isolated to a late payment partition before it reached the executive revenue dashboard.',
    assetName: 'finance.revenue_daily',
    urn: 'urn:li:dataset:(urn:li:dataPlatform:snowflake,finance.revenue_daily,PROD)',
    severity: 'MEDIUM',
    status: 'RESOLVED',
    detectedAt: minutesAgo(210),
    rootCause: 'The payments ingestion job skipped one hourly partition after a transient upstream timeout.',
    affectedAssets: 9,
    mlModelsAtRisk: 0,
    owner: 'Finance Data',
    datahubIncidentUrn: 'urn:li:incident:datasheriff-inc-b912aa0f',
    schemaChanges: [],
    knowledgeWrites: [
      { label: 'Incident entity', value: 'urn:li:incident:datasheriff-inc-b912aa0f', status: 'written' },
      { label: 'Failure-mode tag', value: 'datasheriff-failure-volume-drop', status: 'written' },
      { label: 'Known Failure Modes', value: 'partition replay procedure', status: 'written' },
      { label: 'Blast-radius tags', value: '9 downstream assets', status: 'written' },
      { label: 'Custom properties', value: 'cause, date, severity, fix PR', status: 'written' },
    ],
  },
];

export const MOCK_TRACES: Record<string, AgentStep[]> = {
  'inc-7f3a91c2': [
    {
      id: 'trace-watchdog',
      agentType: 'Watchdog',
      action: 'Assertion failure detected',
      reasoning: 'DataHub assertion orders_customer_id_not_null failed for 15,234 rows. Opened a critical incident and preserved the assertion run as evidence.',
      durationMs: 182,
      status: 'COMPLETED',
      source: 'DataHub Assertions',
    },
    {
      id: 'trace-lineage',
      agentType: 'Lineage Detective',
      action: 'Mapped the full blast radius',
      reasoning: 'Traversed three hops of DataHub lineage: 31 datasets, 12 dashboards, 2 charts, and 2 production ML models depend on the broken customer key.',
      durationMs: 842,
      status: 'COMPLETED',
      source: 'DataHub Context Graph',
    },
    {
      id: 'trace-schema',
      agentType: 'Schema Inspector',
      action: 'Found the breaking schema drift',
      reasoning: 'Compared catalog schema context with the dbt contract. customer_id disappeared as account_id arrived with the same BIGINT type and matching position.',
      durationMs: 614,
      status: 'COMPLETED',
      source: 'Schema metadata + dbt contract',
    },
    {
      id: 'trace-ml',
      agentType: 'ML Impact Assessor',
      action: 'Protected production models',
      reasoning: 'Churn Prediction v2 and LTV Forecast consume customer_id-derived features. Both were marked critical before their next scoring windows.',
      durationMs: 533,
      status: 'COMPLETED',
      source: 'DataHub ML lineage',
    },
    {
      id: 'trace-fix',
      agentType: 'Fix Synthesizer',
      action: 'Generated a grounded compatibility fix',
      reasoning: 'Produced a dbt alias, updated the schema contract, and added a defensive Airflow check. Every identifier came from DataHub metadata—not model guesswork.',
      durationMs: 1_284,
      status: 'COMPLETED',
      source: 'Schema-grounded code generation',
    },
    {
      id: 'trace-memory',
      agentType: 'Knowledge Crystallizer',
      action: 'Write-back ready after approval',
      reasoning: 'The incident entity, failure-mode tag, documentation, custom properties, and 47 blast-radius tags are prepared for DataHub.',
      durationMs: 0,
      status: 'QUEUED',
      source: 'DataHub metadata write-back',
    },
  ],
};

const DBT_FIX = `-- Generated from DataHub schema + lineage context
-- Incident: inc-7f3a91c2

with source_orders as (
    select * from {{ source('app', 'orders') }}
),

compatibility_contract as (
    select
        order_id,
        account_id as customer_id, -- preserve 47 downstream contracts
        order_date,
        status,
        amount
    from source_orders
)

select * from compatibility_contract`;

const SCHEMA_YML = `version: 2

models:
  - name: orders
    description: Core orders model; compatibility preserved by DataSheriff.
    columns:
      - name: customer_id
        description: Stable customer key, sourced from account_id.
        data_type: bigint
        tests:
          - not_null
          - relationships:
              to: ref('customers')
              field: customer_id`;

const AIRFLOW_PATCH = `from airflow.providers.common.sql.sensors.sql import SqlSensor

customer_key_contract = SqlSensor(
    task_id="datasheriff_customer_key_contract",
    conn_id="warehouse",
    sql="""
      select case when count(*) = 0 then 1 else 0 end
      from raw.orders
      where account_id is null
        and loaded_at >= current_date - interval '1 day'
    """,
    mode="reschedule",
    poke_interval=300,
    timeout=3600,
)

customer_key_contract >> run_dbt_orders`;

export const MOCK_ARTIFACTS: Record<string, FixArtifact[]> = {
  'inc-7f3a91c2': [
    { id: 'artifact-dbt', type: 'dbt_fix', title: 'orders.sql', language: 'sql', content: DBT_FIX, prUrl: 'https://github.com/ChaitanyaManik17/datasheriff/blob/main/examples/example_dbt_fix.sql' },
    { id: 'artifact-schema', type: 'schema_yml', title: 'orders.yml', language: 'yaml', content: SCHEMA_YML, prUrl: 'https://github.com/ChaitanyaManik17/datasheriff/tree/main/examples' },
    { id: 'artifact-airflow', type: 'airflow_patch', title: 'contract_check.py', language: 'python', content: AIRFLOW_PATCH, prUrl: 'https://github.com/ChaitanyaManik17/datasheriff/blob/main/examples/example_airflow_patch.py' },
    {
      id: 'artifact-pr',
      type: 'pr_description',
      title: 'PR evidence',
      language: 'markdown',
      prUrl: 'https://github.com/ChaitanyaManik17/datasheriff/blob/main/examples/example_incident_report.md',
      content: `# Preserve the orders customer-key contract

## DataHub evidence
- Assertion: 15,234 null customer_id values
- Root cause: customer_id → account_id schema drift
- Blast radius: 47 assets across three lineage hops
- ML impact: 2 production models at critical risk

## Safe change
Alias account_id back to customer_id, update the dbt contract, and block future null keys before downstream execution.

## Human checkpoint
DataSheriff generated this patch from catalog context. A data owner still approves business semantics before merge.`,
    },
  ],
};

export const MOCK_BLAST_RADIUS: Record<string, BlastRadiusData> = {
  'inc-7f3a91c2': {
    epicenter: 'dbt.orders',
    downstream: ['revenue_metrics', 'customer_360', 'exec_revenue', '+ 42 more'],
    ml_models: [
      { id: 'churn-v2', name: 'Churn Prediction v2', riskScore: 96, impact: 'next score in 41m' },
      { id: 'ltv-v4', name: 'LTV Forecast v4', riskScore: 88, impact: 'training blocked' },
    ],
  },
};

export function tracesFor(incidentId: string): AgentStep[] {
  return MOCK_TRACES[incidentId] ?? MOCK_TRACES['inc-7f3a91c2'];
}

export function artifactsFor(incidentId: string): FixArtifact[] {
  return MOCK_ARTIFACTS[incidentId] ?? MOCK_ARTIFACTS['inc-7f3a91c2'];
}

export function blastRadiusFor(incidentId: string): BlastRadiusData {
  return MOCK_BLAST_RADIUS[incidentId] ?? MOCK_BLAST_RADIUS['inc-7f3a91c2'];
}
