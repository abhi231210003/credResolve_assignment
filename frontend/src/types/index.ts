export type ChannelType = "web_chat" | "whatsapp" | "email" | "voice_callback";
export type ProviderMode = "auto" | "groq" | "ollama" | "resilient_fallback" | "simulate_failure";

export interface Lead {
  id: string;
  name: string;
  email: string;
  phone: string;
  company: string;
  segment: string;
  role_title: string;
  monthly_lans: number | null;
  dpd_focus: string | null;
  current_stack: string | null;
  timeline: string | null;
  budget_acknowledged: boolean;
  contradictions_noted: string | null;
  status: string;
  qualification_score: number;
  recommended_plan: string | null;
  recommended_modules: string[];
  disposition: string;
  primary_intent: string | null;
  primary_objection: string | null;
  competitor_mentioned: string | null;
  preferred_channel: string;
  opt_out: boolean;
  opt_out_reason: string | null;
  escalated_to_human: boolean;
  escalation_reason: string | null;
  followup_count: number;
  next_followup_at: string | null;
  last_contacted_at: string | null;
  interaction_summary: string | null;
  lost_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  lead_id: string;
  channel: string;
  role: "user" | "assistant" | "system";
  content: string;
  intent: string | null;
  sentiment: string | null;
  tool_calls: Array<{ name: string; arguments: Record<string, unknown>; result: Record<string, unknown> }>;
  citations: Array<{ id: string; title: string }>;
  provider_used: string | null;
  model_used: string | null;
  latency_ms: number;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  grounded_score: number;
  flagged_for_review: boolean;
  flag_reason: string | null;
  created_at: string;
}

export interface ScheduledAction {
  id: number;
  lead_id: string;
  action_type: string;
  channel: string;
  scheduled_for: string;
  status: string;
  payload: Record<string, unknown>;
  executed_at: string | null;
  created_at: string;
}

export interface DailyReport {
  id: number;
  report_date: string;
  summary_markdown: string;
  metrics: Record<string, unknown>;
  recommendations: string[];
  generated_by: string;
  created_at: string;
}

export interface EvalRun {
  id: number;
  run_name: string;
  provider_mode: string;
  total_cases: number;
  passed_cases: number;
  avg_latency_ms: number;
  avg_grounded_score: number;
  hallucination_rate: number;
  total_cost_usd: number;
  results: Array<{
    case_id: string;
    name: string;
    passed: boolean;
    checks: Array<{ name: string; passed: boolean }>;
    provider_used: string;
    latency_ms: number;
    grounded_score: number;
    reply_preview: string;
  }>;
  created_at: string;
}
