import {
  A2AManifest,
  AgentDescriptor,
  AirdropSnapshot,
  BountyPacket,
  DashboardData,
  DashboardBundle,
  Experiment,
  IPOCampaign,
  LogEntry,
  Opportunity,
  OrchestratorState,
  OutreachPacket,
  RuntimeState,
  Task
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`API request failed for ${path}`);
  }

  return response.json() as Promise<T>;
}

export function getDashboard(): Promise<DashboardData> {
  return fetchJson<DashboardData>("/dashboard");
}

export function getOpportunities(): Promise<Opportunity[]> {
  return fetchJson<Opportunity[]>("/opportunities");
}

export function getTasks(): Promise<Task[]> {
  return fetchJson<Task[]>("/tasks");
}

export function getBounties(): Promise<BountyPacket[]> {
  return fetchJson<BountyPacket[]>("/bounties");
}

export function getIPOCampaigns(): Promise<IPOCampaign[]> {
  return fetchJson<IPOCampaign[]>("/ipo-campaigns");
}

export function getOutreachQueue(): Promise<OutreachPacket[]> {
  return fetchJson<OutreachPacket[]>("/outreach-queue");
}

export function getExperiments(): Promise<Experiment[]> {
  return fetchJson<Experiment[]>("/experiments");
}

export function getInfluencerFeed(): Promise<LogEntry[]> {
  return fetchJson<LogEntry[]>("/influencer-feed");
}

export function getLogs(): Promise<LogEntry[]> {
  return fetchJson<LogEntry[]>("/logs");
}

export function getAgents(): Promise<AgentDescriptor[]> {
  return fetchJson<AgentDescriptor[]>("/agents");
}

export function getA2AManifest(): Promise<A2AManifest> {
  return fetchJson<A2AManifest>("/a2a/manifest");
}

export function getOrchestrator(): Promise<OrchestratorState> {
  return fetchJson<OrchestratorState>("/orchestrator");
}

export function getAirdrops(): Promise<AirdropSnapshot> {
  return fetchJson<AirdropSnapshot>("/airdrops");
}

export async function huntAndFarmAirdrops(): Promise<{ new: number; skipped: number; total_leads_found: number }> {
  await fetch(`${API_BASE}/airdrops/hunt`, { method: "POST", cache: "no-store" });
  const farm = await fetch(`${API_BASE}/airdrops/farm-cycle`, { method: "POST", cache: "no-store" });
  return farm.json();
}

function settled<T>(result: PromiseSettledResult<T>, fallback: T): T {
  return result.status === "fulfilled" ? result.value : fallback;
}

const EMPTY_RUNTIME: RuntimeState = {
  current_run_id: null,
  current_status: "—",
  current_step: "—",
  started_at: null,
  finished_at: null,
  last_error: null,
  events: [],
};

const EMPTY_DASHBOARD: DashboardData = {
  agent_status: "unknown",
  daily_earnings: 0,
  roi_metrics: { average_roi: 0, total_cost: 0 },
  supervisor: {
    enabled: false,
    interval_seconds: 300,
    run_count: 0,
    last_run_at: null,
    last_error: null,
    last_result_summary: null,
    runtime: EMPTY_RUNTIME,
  },
  runtime: EMPTY_RUNTIME,
  graph: { entrypoint: "—", nodes: [], edges: [] },
  active_tasks: [],
  recent_actions: [],
};

const EMPTY_ORCHESTRATOR: OrchestratorState = {
  enabled: false,
  alpha_mode_active: false,
  first_dollar_earned: false,
  total_runs: 0,
  total_revenue: 0,
  consecutive_zero_runs: 0,
  max_zero_runs: 3,
  pivot_count: 0,
  pivot_history: [],
  current_strategy: { focus: "—", label: "—", instructions: "—", max_tasks: 5, confidence_floor: 0.4 },
  last_run_at: null,
  last_error: null,
  interval_seconds: 300,
};

const EMPTY_MANIFEST: A2AManifest = {
  node_id: "ai-enthusiast",
  name: "AI Enthusiast Agent",
  protocol: "A2A",
  version: "1.0",
  description: "Autonomous earning agent",
  capabilities: [],
  agents: [],
  signal_schema: { required_fields: [], wrapper: "<AI_SIGNAL>" },
};

const EMPTY_AIRDROPS: AirdropSnapshot = {
  total: 0,
  by_status: {},
  harvest_ready: 0,
  harvested: 0,
  farming: 0,
  campaigns: [],
};

export async function getDashboardBundle(): Promise<DashboardBundle> {
  const results = await Promise.allSettled([
    getDashboard(),
    getOpportunities(),
    getTasks(),
    getBounties(),
    getIPOCampaigns(),
    getOutreachQueue(),
    getExperiments(),
    getInfluencerFeed(),
    getLogs(),
    getAgents(),
    getA2AManifest(),
    getOrchestrator(),
    getAirdrops(),
  ]);

  return {
    dashboard:    settled(results[0],  EMPTY_DASHBOARD),
    opportunities:settled(results[1],  []),
    tasks:        settled(results[2],  []),
    bounties:     settled(results[3],  []),
    ipoCampaigns: settled(results[4],  []),
    outreachQueue:settled(results[5],  []),
    experiments:  settled(results[6],  []),
    feed:         settled(results[7],  []),
    logs:         settled(results[8],  []),
    agents:       settled(results[9],  []),
    manifest:     settled(results[10], EMPTY_MANIFEST),
    orchestrator: settled(results[11], EMPTY_ORCHESTRATOR),
    airdrops:     settled(results[12], EMPTY_AIRDROPS),
  };
}
