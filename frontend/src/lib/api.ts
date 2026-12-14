import type {
  ChannelType,
  ChatMessage,
  DailyReport,
  EvalRun,
  Lead,
  ProviderMode,
  ScheduledAction,
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => req<{ status: string; providers: Record<string, unknown> }>("/api/health"),
  listLeads: () => req<Lead[]>("/api/leads"),
  createLead: (payload: {
    name: string;
    email: string;
    company: string;
    segment: string;
    role_title?: string;
    monthly_lans?: number | null;
    dpd_focus?: string;
    preferred_channel?: ChannelType;
  }) => req<Lead>("/api/leads", { method: "POST", body: JSON.stringify(payload) }),
  getMessages: (leadId: string) => req<ChatMessage[]>(`/api/leads/${leadId}/messages`),
  getActions: (leadId: string) => req<ScheduledAction[]>(`/api/leads/${leadId}/actions`),
  chat: (payload: {
    lead_id: string;
    message: string;
    channel: ChannelType;
    provider_override: ProviderMode;
  }) =>
    req<{
      lead: Lead;
      user_message: ChatMessage;
      assistant_message: ChatMessage;
      scheduled_actions: ScheduledAction[];
    }>("/api/chat", { method: "POST", body: JSON.stringify(payload) }),
  runFollowupSweep: (forceDue = true) =>
    req<{
      evaluated_leads: number;
      triggered_followups: number;
      skipped_opt_out: number;
      escalated_to_human: number;
      closed_lost: number;
      actions: Array<Record<string, unknown>>;
    }>(`/api/followups/sweep?force_due=${forceDue}`, { method: "POST" }),
  getAnalytics: () => req<Record<string, any>>("/api/reports/analytics"),
  listDailyReports: () => req<DailyReport[]>("/api/reports/daily"),
  generateDailyReport: () => req<DailyReport>("/api/reports/daily/generate", { method: "POST" }),
  listEvalRuns: () => req<EvalRun[]>("/api/evals/runs"),
  runEvalSuite: (providerMode: ProviderMode = "auto") =>
    req<EvalRun>(`/api/evals/run?provider_mode=${providerMode}`, { method: "POST" }),
  getKnowledge: () => req<{ documents: Array<Record<string, any>>; pricing_plans: Record<string, any> }>("/api/knowledge"),
};
