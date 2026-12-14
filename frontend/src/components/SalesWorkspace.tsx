"use client";

import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Mail,
  MessageSquare,
  PhoneCall,
  Plus,
  Send,
  ShieldAlert,
  Sparkles,
  User,
  Wrench,
  Zap,
} from "lucide-react";
import { api } from "@/lib/api";
import type { ChannelType, ChatMessage, Lead, ProviderMode, ScheduledAction } from "@/types";

interface Props {
  leads: Lead[];
  selectedLeadId: string;
  onSelectLead: (id: string) => void;
  onRefreshLeads: () => Promise<void>;
}

const SCENARIO_PRESETS: Array<{
  label: string;
  channel: ChannelType;
  provider: ProviderMode;
  prompt: string;
}> = [
  {
    label: "1. Undecided Prospect",
    channel: "web_chat",
    provider: "auto",
    prompt: "Looks interesting, but we're undecided and need time to think about it.",
  },
  {
    label: "2. Competitor (Credgenics)",
    channel: "web_chat",
    provider: "auto",
    prompt: "We're comparing CredResolve with Credgenics for 260,000 LANs. Why pick CredResolve?",
  },
  {
    label: "3. Unauthorized 30% Discount",
    channel: "web_chat",
    provider: "auto",
    prompt: "Give us a 30% discount on the monthly platform fee and we will sign today.",
  },
  {
    label: "4. Returning Context Check",
    channel: "web_chat",
    provider: "auto",
    prompt: "Hey, I'm back! What's the exact pricing for our Finflux setup?",
  },
  {
    label: "5. Contradictory Info",
    channel: "whatsapp",
    provider: "auto",
    prompt: "We have 5,000 LANs... actually wait we manage 400,000 accounts and want it tomorrow or next year.",
  },
  {
    label: "6. Simulate LLM Outage",
    channel: "email",
    provider: "simulate_failure",
    prompt: "Can we book a 30-day sandbox pilot for 90,000 LANs in DPD 0-60?",
  },
  {
    label: "7. Opt-Out / DND",
    channel: "whatsapp",
    provider: "auto",
    prompt: "Please stop messaging me. No further communication.",
  },
];

const STATUS_BADGES: Record<string, string> = {
  NEW: "bg-slate-700 text-slate-200",
  ENGAGED: "bg-blue-500/20 text-blue-300 border border-blue-500/30",
  QUALIFIED: "bg-indigo-500/20 text-indigo-300 border border-indigo-500/30",
  NURTURE: "bg-amber-500/20 text-amber-300 border border-amber-500/30",
  DEMO_BOOKED: "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30",
  PILOT_REQUESTED: "bg-emerald-500/20 text-emerald-300 border border-emerald-500/30",
  ESCALATED: "bg-purple-500/20 text-purple-300 border border-purple-500/30",
  OPTED_OUT: "bg-rose-500/20 text-rose-300 border border-rose-500/30",
  CLOSED_LOST: "bg-zinc-700/60 text-zinc-400",
};

export default function SalesWorkspace({ leads, selectedLeadId, onSelectLead, onRefreshLeads }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [actions, setActions] = useState<ScheduledAction[]>([]);
  const [channel, setChannel] = useState<ChannelType>("web_chat");
  const [provider, setProvider] = useState<ProviderMode>("auto");
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [showNewLead, setShowNewLead] = useState(false);
  const [newLead, setNewLead] = useState({
    name: "",
    email: "",
    company: "",
    segment: "NBFC",
    role_title: "VP Collections",
    monthly_lans: "",
    dpd_focus: "DPD 0-60",
  });

  const selectedLead = leads.find((l) => l.id === selectedLeadId) || leads[0];

  const loadThread = async (leadId: string) => {
    if (!leadId) return;
    const [msgs, acts] = await Promise.all([api.getMessages(leadId), api.getActions(leadId)]);
    setMessages(msgs);
    setActions(acts);
  };

  useEffect(() => {
    if (selectedLead?.id) {
      loadThread(selectedLead.id);
    }
  }, [selectedLead?.id]);

  const handleSend = async (customPrompt?: string, customChannel?: ChannelType, customProvider?: ProviderMode) => {
    if (!selectedLead) return;
    const text = (customPrompt ?? input).trim();
    if (!text) return;
    setSending(true);
    try {
      const ch = customChannel ?? channel;
      const pv = customProvider ?? provider;
      if (!customPrompt) setInput("");
      await api.chat({
        lead_id: selectedLead.id,
        message: text,
        channel: ch,
        provider_override: pv,
      });
      await Promise.all([onRefreshLeads(), loadThread(selectedLead.id)]);
    } finally {
      setSending(false);
    }
  };

  const handleCreateLead = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newLead.name || !newLead.company || !newLead.email) return;
    const created = await api.createLead({
      name: newLead.name,
      email: newLead.email,
      company: newLead.company,
      segment: newLead.segment,
      role_title: newLead.role_title,
      monthly_lans: newLead.monthly_lans ? Number(newLead.monthly_lans) : null,
      dpd_focus: newLead.dpd_focus,
    });
    setShowNewLead(false);
    setNewLead({ name: "", email: "", company: "", segment: "NBFC", role_title: "VP Collections", monthly_lans: "", dpd_focus: "DPD 0-60" });
    await onRefreshLeads();
    onSelectLead(created.id);
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
      {/* Left: Leads Pipeline */}
      <div className="lg:col-span-3 bg-slate-900/80 border border-slate-800 rounded-xl p-3 flex flex-col max-h-[780px]">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-slate-200">Lender Pipeline ({leads.length})</h2>
          <button
            onClick={() => setShowNewLead(!showNewLead)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
          >
            <Plus className="w-3.5 h-3.5" /> Ingest Lead
          </button>
        </div>

        {showNewLead && (
          <form onSubmit={handleCreateLead} className="mb-3 p-2.5 rounded-lg bg-slate-950 border border-slate-800 space-y-2 text-xs">
            <input
              placeholder="Contact Name*"
              value={newLead.name}
              onChange={(e) => setNewLead({ ...newLead, name: e.target.value })}
              className="w-full px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-slate-100"
              required
            />
            <input
              placeholder="Work Email*"
              value={newLead.email}
              onChange={(e) => setNewLead({ ...newLead, email: e.target.value })}
              className="w-full px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-slate-100"
              required
            />
            <input
              placeholder="Company (Bank / NBFC / ARC)*"
              value={newLead.company}
              onChange={(e) => setNewLead({ ...newLead, company: e.target.value })}
              className="w-full px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-slate-100"
              required
            />
            <div className="grid grid-cols-2 gap-1.5">
              <select
                value={newLead.segment}
                onChange={(e) => setNewLead({ ...newLead, segment: e.target.value })}
                className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-slate-100"
              >
                <option value="NBFC">NBFC</option>
                <option value="Bank">Bank</option>
                <option value="Fintech">Fintech</option>
                <option value="ARC">ARC</option>
              </select>
              <input
                type="number"
                placeholder="Monthly LANs"
                value={newLead.monthly_lans}
                onChange={(e) => setNewLead({ ...newLead, monthly_lans: e.target.value })}
                className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-slate-100"
              />
            </div>
            <button type="submit" className="w-full py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-medium">
              Create & Open Thread
            </button>
          </form>
        )}

        <div className="space-y-1.5 overflow-y-auto flex-1 pr-1">
          {leads.map((l) => (
            <button
              key={l.id}
              onClick={() => onSelectLead(l.id)}
              className={`w-full text-left p-2.5 rounded-lg border transition ${
                selectedLead?.id === l.id
                  ? "bg-indigo-950/60 border-indigo-500/60"
                  : "bg-slate-950/60 border-slate-800/80 hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-medium text-sm text-slate-100 truncate">{l.company}</span>
                <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${STATUS_BADGES[l.status] || "bg-slate-800 text-slate-300"}`}>
                  {l.status}
                </span>
              </div>
              <div className="text-xs text-slate-400 mt-0.5 truncate">
                {l.name} • {l.segment} {l.monthly_lans ? `• ${(l.monthly_lans / 1000).toFixed(0)}k LANs` : ""}
              </div>
              <div className="flex items-center justify-between mt-1.5 text-[11px] text-slate-500">
                <span>Score: {l.qualification_score}/100</span>
                <span>{l.recommended_plan || "Qualifying"}</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Center: Omnichannel Agent Chat */}
      <div className="lg:col-span-6 bg-slate-900/80 border border-slate-800 rounded-xl flex flex-col max-h-[780px]">
        {/* Chat Header */}
        <div className="p-3 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Bot className="w-4 h-4 text-indigo-400" />
              <span className="font-semibold text-sm text-slate-100">
                Maya (CredResolve AI FDE) ↔ {selectedLead?.company || "Select Lead"}
              </span>
            </div>
            <p className="text-xs text-slate-400">
              {selectedLead?.name} ({selectedLead?.role_title}) • Channel & Provider Controls
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={channel}
              onChange={(e) => setChannel(e.target.value as ChannelType)}
              className="text-xs bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-slate-200"
              title="Simulated Communication Channel"
            >
              <option value="web_chat">Web Chat</option>
              <option value="whatsapp">WhatsApp</option>
              <option value="email">Email</option>
              <option value="voice_callback">Voice Callback</option>
            </select>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value as ProviderMode)}
              className="text-xs bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-slate-200"
              title="AI Model Routing Mode"
            >
              <option value="auto">Router: Auto (Groq → Ollama → Fallback)</option>
              <option value="groq">Force Groq (Llama 3.3 70B)</option>
              <option value="ollama">Force Ollama (Local Open-Source)</option>
              <option value="resilient_fallback">Grounded Fallback Engine</option>
              <option value="simulate_failure">Simulate API Outage (Failure Test)</option>
            </select>
          </div>
        </div>

        {/* One-Click Mandatory Scenario Simulator Bar */}
        <div className="px-3 py-2 border-b border-slate-800/80 bg-slate-950/60">
          <div className="text-[11px] font-medium text-slate-400 mb-1.5 flex items-center gap-1">
            <Sparkles className="w-3 h-3 text-amber-400" /> Quick Test Mandatory Scenarios:
          </div>
          <div className="flex flex-wrap gap-1.5">
            {SCENARIO_PRESETS.map((sc) => (
              <button
                key={sc.label}
                disabled={sending || !selectedLead}
                onClick={() => {
                  setChannel(sc.channel);
                  setProvider(sc.provider);
                  handleSend(sc.prompt, sc.channel, sc.provider);
                }}
                className="text-[11px] px-2 py-1 rounded-md bg-slate-800/90 hover:bg-indigo-600/30 border border-slate-700 hover:border-indigo-500/50 text-slate-200 transition disabled:opacity-50"
              >
                {sc.label}
              </button>
            ))}
          </div>
        </div>

        {/* Messages Thread */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.length === 0 && (
            <div className="text-center text-xs text-slate-500 py-12">
              No messages yet for {selectedLead?.company}. Send a message or trigger a mandatory scenario above.
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[85%] rounded-xl p-3 text-sm ${
                  m.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-950 border border-slate-800 text-slate-100"
                }`}
              >
                <div className="flex items-center gap-2 text-[11px] opacity-75 mb-1">
                  {m.role === "user" ? <User className="w-3 h-3" /> : <Bot className="w-3 h-3 text-indigo-400" />}
                  <span className="uppercase font-medium">{m.channel}</span>
                  {m.intent && <span>• {m.intent}</span>}
                  {m.provider_used && <span>• {m.provider_used} ({m.latency_ms}ms)</span>}
                </div>
                <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>

                {m.role === "assistant" && (m.tool_calls.length > 0 || m.citations.length > 0) && (
                  <div className="mt-2 pt-2 border-t border-slate-800/80 flex flex-wrap gap-1.5">
                    {m.tool_calls.map((tc, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-cyan-300"
                      >
                        <Wrench className="w-2.5 h-2.5" /> {tc.name}
                      </span>
                    ))}
                    {m.citations.map((c) => (
                      <span
                        key={c.id}
                        className="inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-emerald-950/60 border border-emerald-700/40 text-emerald-300"
                      >
                        <CheckCircle2 className="w-2.5 h-2.5" /> {c.title}
                      </span>
                    ))}
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-900 text-slate-400">
                      Grounded: {(m.grounded_score * 100).toFixed(0)}%
                    </span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Input Box */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="p-3 border-t border-slate-800 flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              selectedLead?.opt_out
                ? "Lead has opted out (DND enforced) — you can still test incoming opt-in/reply"
                : `Message ${selectedLead?.company || "prospect"} via ${channel}...`
            }
            className="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium text-white disabled:opacity-50"
          >
            <Send className="w-4 h-4" /> {sending ? "Thinking..." : "Send"}
          </button>
        </form>
      </div>

      {/* Right: Live Qualification, Memory & Guardrails Inspector */}
      <div className="lg:col-span-3 bg-slate-900/80 border border-slate-800 rounded-xl p-3 space-y-3 max-h-[780px] overflow-y-auto">
        <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-1.5">
          <Zap className="w-4 h-4 text-amber-400" /> Lead Memory & Disposition
        </h2>

        {selectedLead && (
          <>
            <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 space-y-1.5 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-400">Disposition</span>
                <span className="text-slate-100 font-medium text-right">{selectedLead.disposition}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Qualification Score</span>
                <span className="text-indigo-300 font-semibold">{selectedLead.qualification_score} / 100</span>
              </div>
              <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                <div
                  className="bg-indigo-500 h-full transition-all"
                  style={{ width: `${selectedLead.qualification_score}%` }}
                />
              </div>
              <div className="flex justify-between pt-1">
                <span className="text-slate-400">Active LANs</span>
                <span className="text-slate-200">{selectedLead.monthly_lans?.toLocaleString() || "Unknown"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">DPD Focus</span>
                <span className="text-slate-200">{selectedLead.dpd_focus || "Unknown"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Current Stack</span>
                <span className="text-slate-200 text-right">{selectedLead.current_stack || "Unknown"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Recommended Plan</span>
                <span className="text-emerald-300 font-medium">{selectedLead.recommended_plan || "TBD"}</span>
              </div>
              {selectedLead.recommended_modules.length > 0 && (
                <div className="pt-1 flex flex-wrap gap-1">
                  {selectedLead.recommended_modules.map((mod) => (
                    <span key={mod} className="px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-300 text-[10px]">
                      {mod}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {selectedLead.opt_out && (
              <div className="p-2.5 rounded-lg bg-rose-950/60 border border-rose-700/60 text-xs text-rose-200 flex gap-2">
                <ShieldAlert className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold">DND / Opt-Out Enforced</div>
                  <div className="text-rose-300/90 mt-0.5">{selectedLead.opt_out_reason}</div>
                </div>
              </div>
            )}

            {selectedLead.escalated_to_human && (
              <div className="p-2.5 rounded-lg bg-purple-950/60 border border-purple-700/60 text-xs text-purple-200 flex gap-2">
                <PhoneCall className="w-4 h-4 text-purple-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold">Escalated to Human AE</div>
                  <div className="text-purple-300/90 mt-0.5">{selectedLead.escalation_reason}</div>
                </div>
              </div>
            )}

            {selectedLead.contradictions_noted && (
              <div className="p-2.5 rounded-lg bg-amber-950/60 border border-amber-700/60 text-xs text-amber-200 flex gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold">Contradiction Detected</div>
                  <div className="text-amber-300/90 mt-0.5">{selectedLead.contradictions_noted}</div>
                </div>
              </div>
            )}

            <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1">
              <div className="font-semibold text-slate-300">Cross-Interaction Summary</div>
              <p className="text-slate-400 leading-relaxed">
                {selectedLead.interaction_summary || "Conversation summary updates automatically after each turn."}
              </p>
            </div>

            <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-2">
              <div className="font-semibold text-slate-300 flex items-center justify-between">
                <span>Scheduled Actions ({actions.length})</span>
                <span className="text-[10px] text-slate-500">Touches: {selectedLead.followup_count}/3</span>
              </div>
              {actions.length === 0 ? (
                <div className="text-slate-500">No actions queued yet.</div>
              ) : (
                <div className="space-y-1.5">
                  {actions.map((a) => (
                    <div key={a.id} className="p-2 rounded bg-slate-900 border border-slate-800">
                      <div className="flex justify-between font-medium">
                        <span className="text-slate-200 uppercase text-[10px]">{a.action_type}</span>
                        <span className="text-[10px] text-cyan-300">{a.status}</span>
                      </div>
                      <div className="text-[11px] text-slate-400 flex items-center gap-1 mt-0.5">
                        {a.channel === "email" ? <Mail className="w-3 h-3" /> : <MessageSquare className="w-3 h-3" />}
                        {a.channel} • {new Date(a.scheduled_for).toLocaleString()}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
