"use client";

export type User = {
  id: string;
  name: string;
  email: string;
  created_at: string;
};

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: User;
};

export type RiskLevel = "low" | "medium" | "high";
export type WorkflowStatus = "draft" | "active" | "paused" | "completed" | "declined";

export type WorkflowPayload = {
  title: string;
  description: string;
  category: string;
  weekly_hours: number;
  duration_weeks: number;
  deadline: string;
  workload_level: number;
  sleep_level: number;
  stress_level: number;
  focus_level: number;
  confidence_level: number;
  status: WorkflowStatus;
};

export type Workflow = WorkflowPayload & {
  id: string;
  user_id: string;
  future_impact_score: number;
  sleep_risk: RiskLevel;
  stress_risk: RiskLevel;
  deadline_conflict_risk: RiskLevel;
  predicted_regret_window: string;
  recommendation: string;
  explanation_points: string[];
  timeline: Array<{
    week: number;
    workload: number;
    sleep: number;
    stress: number;
    focus: number;
  }>;
  created_at: string;
  updated_at: string;
};

export type BaselinePayload = {
  avg_sleep_hours: number;
  min_sleep_hours: number;
  current_open_commitments: number;
  weekly_deep_work_hours: number;
  weekly_creative_output_score: number;
  current_cognitive_load: number;
  stress_threshold: number;
  focus_threshold: number;
  overload_signals: string[];
  calibration_answers: Array<{ question_id: string; answer: string }>;
};

export type Baseline = BaselinePayload & {
  id: string;
  user_id: string;
  baseline_snapshot: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type DailySignalPayload = {
  signal_date: string;
  sleep_hours: number;
  tasks_completed: number;
  tasks_planned: number;
  mood: number;
  open_commitments: number;
  stress_level: number;
  focus_level: number;
  free_text?: string;
};

export type DailySignal = DailySignalPayload & {
  id: string;
  user_id: string;
  drift_flag: "ok" | "caution" | "danger";
  drift_reasoning: string;
  trend_summary: Record<string, unknown>;
  should_resimulate: boolean;
  created_at: string;
};

export type DecisionPayload = {
  title: string;
  prompt: string;
  category: string;
  option_a_label: string;
  option_a_description: string;
  option_a_weekly_hours: number;
  option_b_label: string;
  option_b_description: string;
  option_b_weekly_hours: number;
  deadline?: string | null;
};

export type Trajectory = {
  id: string;
  decision_id: string;
  option_key: "A" | "B";
  option_label: string;
  track: "optimistic" | "realistic" | "risky";
  confidence_score: number;
  pattern_evidence: string[];
  insight: string;
  weeks: Array<{
    week: number;
    sleep: number;
    energy: number;
    commitments: number;
    deep_work: number;
  }>;
  created_at: string;
};

export type Decision = DecisionPayload & {
  id: string;
  user_id: string;
  status: string;
  selected_option: "A" | "B" | null;
  selected_at: string | null;
  context_snapshot: {
    history_thin?: boolean;
    wellbeing?: { status?: string; evidence?: string[] };
    similar_decisions?: Array<{ id: string; title: string; created_at: string; similarity: number }>;
    memory_attachments?: Array<{ id: string; title: string; source_type: string; created_at: string; similarity: number }>;
  };
  orchestrator_payload: Record<string, string | number | boolean>;
  created_at: string;
  updated_at: string;
  trajectories: Trajectory[];
};

export type ReflectiveInsight = {
  id: string;
  category: string;
  insight: string;
  evidence_summary: Record<string, unknown>;
  model_calibration: Record<string, unknown>;
  updated_at: string;
};

export type MemoryAttachment = {
  id: string;
  user_id: string;
  title: string;
  source_type: string;
  content_text: string;
  source_metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type DashboardMemory = {
  baseline: Baseline | null;
  latest_signal: DailySignal | null;
  active_decision: Decision | null;
  reflective_insight: ReflectiveInsight | null;
  drift_flag: "ok" | "caution" | "danger";
  recent_agent_runs: Array<{
    id: string;
    trigger_type: string;
    decision_id: string | null;
    signal_id: string | null;
    pipeline_trace: Array<Record<string, unknown>>;
    final_payload: Record<string, unknown>;
    created_at: string;
  }>;
  recent_memory_attachments: MemoryAttachment[];
};

export type PaperclipOps = {
  paperclip: {
    configured: boolean;
    base_url: string;
    company_id: string | null;
    agents: Array<{
      id: string;
      name: string;
      role: string;
      title: string | null;
      status: string;
      reportsTo: string | null;
      adapterType: string;
      lastHeartbeatAt: string | null;
      capabilities: string | null;
      metadata: Record<string, unknown> | null;
    }>;
    agent_error: string | null;
  };
  events: Array<{
    id: string;
    event_id: string;
    name: string;
    status: string;
    attempts: number;
    payload: Record<string, unknown>;
    result: Record<string, unknown> | null;
    last_error: string | null;
    created_at: string;
    updated_at: string;
  }>;
  agent_runs: Array<{
    id: string;
    trigger_type: string;
    decision_id: string | null;
    signal_id: string | null;
    pipeline_trace: Array<Record<string, unknown>>;
    final_payload: Record<string, unknown>;
    created_at: string;
  }>;
  governance_runs: Array<{
    id: string;
    action_type: string;
    status: string;
    budget_limit: number;
    estimated_cost: number;
    approval_required: boolean;
    approval_granted: boolean;
    reason: string;
    metadata_payload: Record<string, unknown>;
    created_at: string;
  }>;
  audit: Array<{
    id: string;
    action: string;
    detail: string;
    rules_used: Array<Record<string, unknown>>;
    final_recommendation: string;
    created_at: string;
  }>;
};

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  auth?: boolean;
};

const WORKFLOW_CACHE_KEY = "regret_os_workflows_cache";
const API_BASE = "/api/backend";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function clearAuthSession(): Promise<void> {
  await fetch("/api/auth/sign-out", {
    method: "POST",
    cache: "no-store",
    credentials: "include",
  });
}

export function readCachedWorkflows(): Workflow[] {
  if (typeof window === "undefined") {
    return [];
  }
  try {
    return JSON.parse(window.localStorage.getItem(WORKFLOW_CACHE_KEY) || "[]") as Workflow[];
  } catch {
    return [];
  }
}

export function cacheWorkflows(items: Workflow[]): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem(WORKFLOW_CACHE_KEY, JSON.stringify(items));
}

export function upsertCachedWorkflow(item: Workflow): void {
  const existing = readCachedWorkflows().filter((workflow) => workflow.id !== item.id);
  cacheWorkflows([item, ...existing]);
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers({ Accept: "application/json" });
  if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
    cache: "no-store",
    credentials: "include",
  });

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join(" ")
      : detail || "Regret OS could not complete the request.";
    throw new ApiError(message, response.status);
  }

  return payload as T;
}
