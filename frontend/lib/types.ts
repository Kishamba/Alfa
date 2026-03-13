export type Task = {
  id: number;
  task_type: string;
  status: string;
  input_payload: Record<string, unknown>;
  execution_logs: string[];
  result: Record<string, unknown>;
  revenue_generated: number;
  cost_incurred: number;
  created_at: string;
  updated_at: string;
};

export type Opportunity = {
  id: number;
  source: string;
  niche: string;
  platform: string;
  title: string;
  idea: string;
  confidence: number;
  estimated_roi: number;
  estimated_payout: number;
  difficulty: string;
  status: string;
  created_at: string;
  updated_at: string;
};

export type Experiment = {
  id: number;
  name: string;
  channel: string;
  status: string;
  traffic: number;
  conversions: number;
  revenue: number;
  notes: string;
};

export type LogEntry = {
  id: number;
  action_type: string;
  status: string;
  message: string;
  payload: Record<string, unknown>;
  created_at: string;
};

export type DashboardData = {
  agent_status: string;
  daily_earnings: number;
  roi_metrics: {
    average_roi: number;
    total_cost: number;
  };
  supervisor: {
    enabled: boolean;
    interval_seconds: number;
    last_run_at: string | null;
    last_error: string | null;
    run_count: number;
    last_result_summary: Record<string, unknown> | null;
    runtime: RuntimeState;
  };
  runtime: RuntimeState;
  graph: {
    entrypoint: string;
    nodes: string[];
    edges: string[][];
  };
  active_tasks: Task[];
  recent_actions: Array<{
    id: number;
    action_type: string;
    status: string;
    message: string;
    created_at: string;
  }>;
};

export type RuntimeEvent = {
  type: string;
  run_id: string | null;
  agent_id?: string;
  summary?: string;
  payload?: Record<string, unknown>;
  timestamp: string;
  message?: string;
  report?: Record<string, unknown>;
};

export type RuntimeState = {
  current_run_id: string | null;
  current_status: string;
  current_step: string;
  started_at: string | null;
  finished_at: string | null;
  last_error: string | null;
  events: RuntimeEvent[];
};

export type AgentDescriptor = {
  agent_id: string;
  name: string;
  role: string;
  capabilities: string[];
  status: string;
};

export type A2AManifest = {
  node_id: string;
  name: string;
  protocol: string;
  version: string;
  description: string;
  capabilities: string[];
  agents: AgentDescriptor[];
  signal_schema: {
    required_fields: string[];
    wrapper: string;
  };
};

export type DashboardBundle = {
  dashboard: DashboardData;
  opportunities: Opportunity[];
  tasks: Task[];
  bounties: BountyPacket[];
  ipoCampaigns: IPOCampaign[];
  outreachQueue: OutreachPacket[];
  experiments: Experiment[];
  feed: LogEntry[];
  logs: LogEntry[];
  agents: AgentDescriptor[];
  manifest: A2AManifest;
  orchestrator: OrchestratorState;
  airdrops: AirdropSnapshot;
};

export type BountyPacket = {
  id: number;
  title: string;
  source: string;
  status: string;
  queue_status: string;
  delivery_channel: string;
  artifact_path: string;
  proposal: string;
  outreach_message: string;
  created_at: string;
};

export type OutreachPacket = {
  task_id: number;
  title: string;
  queue_status: string;
  delivery_channel: string;
  subject: string;
  message: string;
  call_to_action: string;
  artifact_path: string;
  created_at: string;
};

export type OrchestratorStrategy = {
  focus: string;
  label: string;
  instructions: string;
  max_tasks: number;
  confidence_floor: number;
};

export type OrchestratorState = {
  enabled: boolean;
  alpha_mode_active: boolean;
  first_dollar_earned: boolean;
  total_runs: number;
  consecutive_zero_runs: number;
  max_zero_runs: number;
  total_revenue: number;
  current_strategy: OrchestratorStrategy;
  pivot_count: number;
  pivot_history: Array<{ timestamp: string; from_strategy: string; to_strategy: string; reason: string }>;
  last_run_at: string | null;
  last_error: string | null;
  interval_seconds: number;
};

export type IPOCampaign = {
  id: number;
  title: string;
  source: string;
  status: string;
  artifact_path: string;
  target_url?: string;
  goal: string;
  reward_model: string;
  proof_items_collected: string[];
  reward_status: string;
  reward_notes: string;
  user_action_request?: {
    title: string;
    url: string;
    blocker: string;
    steps: string[];
  };
  user_notification?: {
    telegram_message_id: number;
    chat_id: string;
    text: string;
  };
  browser_run?: {
    runner_status: string;
    mode: string;
    url: string;
    page_title: string;
    content_preview: string;
    screenshot_path: string;
    storage_state_loaded?: boolean;
    user_data_dir_loaded?: boolean;
    auth_state?: {
      authenticated: boolean;
      signals: string[];
    };
    wallet_profile?: {
      label: string;
      configured: boolean;
      address_masked: string;
    };
    candidate_actions?: {
      wallet_actions: string[];
      social_actions: string[];
      proof_actions: string[];
      quest_actions: string[];
    };
    campaign_candidates?: Array<{
      title: string;
      url: string;
    }>;
    required_task_steps?: Array<{
      task: string;
      status: string;
    }>;
    action_attempt?: {
      status: string;
      details: string;
      clicked_label?: string;
      result_url?: string;
    } | null;
    campaign_selection?: {
      status: string;
      details: string;
      title?: string;
      url?: string;
    } | null;
    quest_detail?: {
      task_actions: {
        follow_actions: string[];
        join_actions: string[];
        verify_actions: string[];
        claim_actions: string[];
        proof_actions: string[];
        login_actions: string[];
      };
      detail_blockers: string[];
      detail_title: string;
      detail_url: string;
      detail_preview: string;
    } | null;
    platform_login_attempt?: {
      status: string;
      label: string;
      result_url: string;
      details: string;
    } | null;
    task_action_attempt?: {
      status: string;
      action_group: string;
      label: string;
      result_url: string;
      details: string;
    } | null;
    step_trace?: Array<{
      step: string;
      status: string;
      details: string;
    }>;
    observed_signals: Array<{
      task: string;
      observed: boolean;
    }>;
  };
  created_at: string;
};


export type AirdropTask = {
  id: string;
  name: string;
  type: string;
  done: boolean;
  proof?: string;
  completed_at?: string;
};

export type AirdropCampaign = {
  id: number;
  name: string;
  platform: string;
  project_name: string;
  campaign_url: string;
  status: string;
  tier: string;
  confidence: number;
  tasks_done: number;
  tasks_total: number;
  tasks_json: AirdropTask[];
  harvest_token: string;
  harvest_amount_expected: number;
  harvest_amount_received: number;
  wallet_address: string;
  tags: string[];
  last_checked_at: string | null;
  created_at: string | null;
};

export type AirdropSnapshot = {
  total: number;
  by_status: Record<string, number>;
  harvest_ready: number;
  harvested: number;
  farming: number;
  campaigns: AirdropCampaign[];
};
