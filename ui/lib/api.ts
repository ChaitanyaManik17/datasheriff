import {
  AgentStep,
  BlastRadiusData,
  FixArtifact,
  Incident,
  IncidentSeverity,
  IncidentStatus,
  MOCK_INCIDENTS,
  artifactsFor,
  blastRadiusFor,
  tracesFor,
} from './mock-data';

export type { Incident } from './mock-data';

export interface SystemStatus {
  mode: 'live' | 'demo';
  label: string;
  lastCheck: string | null;
}

const REQUEST_TIMEOUT_MS = 1_500;

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(path, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init?.headers },
      signal: controller.signal,
    });
    if (!response.ok) throw new Error(`Request failed with ${response.status}`);
    return (await response.json()) as T;
  } finally {
    window.clearTimeout(timeout);
  }
}

type ApiIncident = {
  id: string;
  urn: string;
  status: string;
  details?: Partial<Incident> & Record<string, unknown>;
  created_at: string;
};

function normalizeSeverity(value: unknown): IncidentSeverity {
  const normalized = String(value ?? 'HIGH').toUpperCase();
  return ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].includes(normalized)
    ? (normalized as IncidentSeverity)
    : 'HIGH';
}

function normalizeStatus(value: unknown): IncidentStatus {
  const normalized = String(value ?? 'OPEN').toUpperCase();
  const aliases: Record<string, IncidentStatus> = {
    DETECTED: 'OPEN',
    INVESTIGATING: 'IN_PROGRESS',
    FIX_GENERATED: 'WAITING_APPROVAL',
    PENDING_APPROVAL: 'WAITING_APPROVAL',
    WRITTEN_BACK: 'RESOLVED',
    RESOLVED: 'RESOLVED',
    OPEN: 'OPEN',
  };
  return aliases[normalized] ?? 'IN_PROGRESS';
}

function fromApi(record: ApiIncident): Incident {
  const details = record.details ?? {};
  const fallback = MOCK_INCIDENTS[0];
  const urnParts = record.urn.split(',');
  const inferredName = urnParts.length > 1 ? urnParts[1] : record.urn;
  return {
    ...fallback,
    id: record.id,
    urn: record.urn,
    title: String(details.title ?? 'Data quality incident detected'),
    description: String(details.description ?? details.reason ?? 'DataSheriff is investigating this DataHub signal.'),
    assetName: String(details.assetName ?? inferredName),
    severity: normalizeSeverity(details.severity),
    status: normalizeStatus(record.status),
    detectedAt: record.created_at,
    rootCause: String(details.rootCause ?? details.root_cause ?? 'Investigation in progress'),
    affectedAssets: Number(details.affectedAssets ?? details.affected_assets ?? 0),
    mlModelsAtRisk: Number(details.mlModelsAtRisk ?? details.ml_models_at_risk ?? 0),
    owner: String(details.owner ?? 'Data Platform'),
  };
}

export async function fetchIncidents(): Promise<Incident[]> {
  try {
    const records = await requestJson<ApiIncident[]>('/api/incidents');
    return records.length ? records.map(fromApi) : MOCK_INCIDENTS;
  } catch {
    return MOCK_INCIDENTS;
  }
}

export async function fetchIncident(incidentId: string): Promise<Incident> {
  try {
    const record = await requestJson<ApiIncident>(`/api/incidents/${incidentId}`);
    return fromApi(record);
  } catch {
    return MOCK_INCIDENTS.find((incident) => incident.id === incidentId) ?? MOCK_INCIDENTS[0];
  }
}

export async function fetchAgentTraces(incidentId: string): Promise<AgentStep[]> {
  try {
    const response = await requestJson<{ traces: AgentStep[] }>(`/api/incidents/${incidentId}/traces`);
    return response.traces?.length ? response.traces : tracesFor(incidentId);
  } catch {
    return tracesFor(incidentId);
  }
}

export async function fetchFixArtifacts(incidentId: string): Promise<FixArtifact[]> {
  try {
    const response = await requestJson<{ artifacts: FixArtifact[] | Record<string, unknown> }>(`/api/incidents/${incidentId}/artifacts`);
    return Array.isArray(response.artifacts) && response.artifacts.length
      ? response.artifacts
      : artifactsFor(incidentId);
  } catch {
    return artifactsFor(incidentId);
  }
}

export async function fetchBlastRadius(incidentId: string): Promise<BlastRadiusData> {
  try {
    const response = await requestJson<BlastRadiusData>(`/api/incidents/${incidentId}/blast-radius`);
    return response.downstream?.length ? response : blastRadiusFor(incidentId);
  } catch {
    return blastRadiusFor(incidentId);
  }
}

export async function fetchSystemStatus(): Promise<SystemStatus> {
  try {
    const status = await requestJson<{ is_running: boolean; last_check: string | null }>('/api/watchdog/status');
    return {
      mode: 'live',
      label: status.is_running ? 'DataHub monitor live' : 'DataHub monitor paused',
      lastCheck: status.last_check,
    };
  } catch {
    return { mode: 'demo', label: 'Guided demo · DataHub snapshot', lastCheck: null };
  }
}

export async function approveFix(incidentId: string): Promise<boolean> {
  try {
    await requestJson(`/api/incidents/${incidentId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ approved: true, comments: 'Approved from DataSheriff command center' }),
    });
    return true;
  } catch {
    await new Promise((resolve) => window.setTimeout(resolve, 700));
    return true;
  }
}
