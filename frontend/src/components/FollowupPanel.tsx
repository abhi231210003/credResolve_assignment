"use client";

import React, { useState } from "react";
import { Play, ShieldCheck, RefreshCw, AlertCircle } from "lucide-react";
import { api } from "@/lib/api";
import type { Lead } from "@/types";

interface Props {
  leads: Lead[];
  onRefreshLeads: () => Promise<void>;
}

export default function FollowupPanel({ leads, onRefreshLeads }: Props) {
  const [running, setRunning] = useState(false);
  const [lastResult, setLastResult] = useState<Record<string, any> | null>(null);

  const handleSweep = async (forceDue: boolean) => {
    setRunning(true);
    try {
      const res = await api.runFollowupSweep(forceDue);
      setLastResult(res);
      await onRefreshLeads();
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-slate-100">Autonomous Follow-Up Orchestrator (Aastra Cadence)</h2>
          <p className="text-xs text-slate-400 mt-1">
            Independently decides who needs follow-up, channel rotation (WhatsApp → Email → Voice Callback), context carryover,
            max-touch auto-closure (3 touches → CLOSED_LOST), human escalation, and strict DND/opt-out suppression.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            disabled={running}
            onClick={() => handleSweep(false)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200 border border-slate-700"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Run Scheduled Due Check
          </button>
          <button
            disabled={running}
            onClick={() => handleSweep(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
          >
            <Play className="w-3.5 h-3.5" /> {running ? "Evaluating..." : "Execute Autonomous Follow-Up Sweep"}
          </button>
        </div>
      </div>

      {lastResult && (
        <div className="bg-slate-900/80 border border-indigo-500/40 rounded-xl p-4 space-y-3">
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Leads Evaluated</div>
              <div className="text-xl font-bold text-slate-100">{lastResult.evaluated_leads}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Follow-Ups Sent</div>
              <div className="text-xl font-bold text-emerald-400">{lastResult.triggered_followups}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Opt-Outs Skipped</div>
              <div className="text-xl font-bold text-rose-400">{lastResult.skipped_opt_out}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Escalated to AE</div>
              <div className="text-xl font-bold text-purple-400">{lastResult.escalated_to_human}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
              <div className="text-xs text-slate-400">Auto Closed Lost</div>
              <div className="text-xl font-bold text-amber-400">{lastResult.closed_lost}</div>
            </div>
          </div>

          <div className="space-y-2">
            <div className="text-xs font-semibold text-slate-300">Autonomous Decisions Made This Sweep:</div>
            {(lastResult.actions || []).length === 0 ? (
              <div className="text-xs text-slate-500">All eligible leads are up to date.</div>
            ) : (
              (lastResult.actions as Array<Record<string, any>>).map((act, idx) => (
                <div key={idx} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-100">{act.company}</span>
                    <span className="px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 text-[11px] font-medium">
                      {act.decision} {act.channel ? `• ${act.channel}` : ""}
                    </span>
                  </div>
                  {act.message_preview && <p className="text-slate-300">{act.message_preview}</p>}
                  {act.reason && <p className="text-amber-300">{act.reason}</p>}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4">
        <h3 className="text-sm font-semibold text-slate-200 mb-3">Lead Follow-Up Eligibility & Consent Matrix</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 pr-3">Company</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Score</th>
                <th className="py-2 pr-3">Touches</th>
                <th className="py-2 pr-3">Preferred Channel</th>
                <th className="py-2 pr-3">Consent / Guardrail</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {leads.map((l) => (
                <tr key={l.id}>
                  <td className="py-2.5 pr-3 font-medium text-slate-200">{l.company}</td>
                  <td className="py-2.5 pr-3 text-slate-300">{l.status}</td>
                  <td className="py-2.5 pr-3 text-indigo-300">{l.qualification_score}</td>
                  <td className="py-2.5 pr-3 text-slate-300">{l.followup_count} / 3</td>
                  <td className="py-2.5 pr-3 text-slate-300">{l.preferred_channel}</td>
                  <td className="py-2.5 pr-3">
                    {l.opt_out ? (
                      <span className="inline-flex items-center gap-1 text-rose-400">
                        <AlertCircle className="w-3.5 h-3.5" /> Suppressed (Opt-Out)
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-emerald-400">
                        <ShieldCheck className="w-3.5 h-3.5" /> Consented
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
