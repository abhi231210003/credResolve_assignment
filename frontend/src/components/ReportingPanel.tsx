"use client";

import React, { useEffect, useState } from "react";
import { BarChart3, Download, FileText, RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "@/lib/api";
import type { DailyReport } from "@/types";

export default function ReportingPanel() {
  const [analytics, setAnalytics] = useState<Record<string, any> | null>(null);
  const [reports, setReports] = useState<DailyReport[]>([]);
  const [loading, setLoading] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const [an, reps] = await Promise.all([api.getAnalytics(), api.listDailyReports()]);
      setAnalytics(an);
      setReports(reps);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleGenerate = async () => {
    setLoading(true);
    try {
      await api.generateDailyReport();
      await loadData();
    } finally {
      setLoading(false);
    }
  };

  const downloadMarkdown = (rep: DailyReport) => {
    const blob = new Blob([rep.summary_markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `credresolve-daily-report-${rep.report_date}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const funnel = analytics?.funnel || {};
  const demand = analytics?.demand || {};
  const telemetry = analytics?.ai_telemetry || {};
  const latestReport = reports[0];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900/80 border border-slate-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-indigo-400" /> Automated Business Intelligence & Daily Management Reports
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-time funnel conversions, product demand, objection patterns, AI latency/cost economics, and automated daily briefings.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={loadData}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 border border-slate-700"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
          >
            <FileText className="w-3.5 h-3.5" /> Generate Daily Report Now
          </button>
        </div>
      </div>

      {/* Top KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400">Total Leads</div>
          <div className="text-2xl font-bold text-slate-100">{funnel.total_leads ?? 0}</div>
        </div>
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400">Qualification Rate</div>
          <div className="text-2xl font-bold text-indigo-400">{funnel.qualification_rate_pct ?? 0}%</div>
        </div>
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400">Conversion Rate</div>
          <div className="text-2xl font-bold text-emerald-400">{funnel.conversion_rate_pct ?? 0}%</div>
        </div>
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400">Avg AI Latency</div>
          <div className="text-2xl font-bold text-cyan-400">{telemetry.avg_latency_ms ?? 0} ms</div>
        </div>
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400">Grounding Score</div>
          <div className="text-2xl font-bold text-emerald-300">
            {((telemetry.avg_grounded_score ?? 1) * 100).toFixed(1)}%
          </div>
        </div>
        <div className="p-3 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-xs text-slate-400">Total AI Cost</div>
          <div className="text-2xl font-bold text-amber-300">${(telemetry.total_cost_usd ?? 0).toFixed(4)}</div>
        </div>
      </div>

      {/* Funnel + Demand + Telemetry */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">Product Module Demand</h3>
          <div className="space-y-2">
            {Object.entries(demand.product_modules || {}).map(([mod, count]) => {
              const max = Math.max(...Object.values((demand.product_modules || { a: 1 }) as Record<string, number>), 1);
              const pct = Math.round(((count as number) / max) * 100);
              return (
                <div key={mod} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-300">{mod}</span>
                    <span className="text-indigo-300 font-medium">{String(count)} leads</span>
                  </div>
                  <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                    <div className="bg-indigo-500 h-full" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
          <h4 className="text-xs font-semibold text-slate-400 pt-2">Competitors Mentioned</h4>
          <div className="flex flex-wrap gap-1.5">
            {Object.entries(demand.competitors_mentioned || {}).map(([comp, cnt]) => (
              <span key={comp} className="text-xs px-2 py-1 rounded bg-slate-800 text-amber-300">
                {comp}: {String(cnt)}
              </span>
            ))}
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">Objections & Lost-Sale Analysis</h3>
          <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
            {(analytics?.objections || []).map((o: Record<string, string>, idx: number) => (
              <div key={idx} className="p-2 rounded bg-slate-950 border border-slate-800 text-xs">
                <div className="font-semibold text-slate-200">
                  {o.company} <span className="text-[10px] text-slate-400">({o.status})</span>
                </div>
                <div className="text-slate-400 mt-0.5">{o.objection}</div>
              </div>
            ))}
            {(analytics?.lost_sales || []).map((l: Record<string, string>, idx: number) => (
              <div key={`lost-${idx}`} className="p-2 rounded bg-rose-950/30 border border-rose-800/40 text-xs">
                <div className="font-semibold text-rose-300">Lost Sale: {l.company}</div>
                <div className="text-rose-200/80 mt-0.5">{l.reason}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-200">AI Reliability & Review Queue</h3>
          <div className="text-xs space-y-1 text-slate-300">
            <div>Provider Mix: {JSON.stringify(telemetry.provider_breakdown || {})}</div>
            <div>P95 Latency: {telemetry.p95_latency_ms ?? 0} ms</div>
            <div>Cost / Interaction: ${(telemetry.cost_per_interaction_usd ?? 0).toFixed(6)}</div>
            <div>Cost / Conversion: ${(telemetry.cost_per_conversion_usd ?? 0).toFixed(6)}</div>
          </div>
          <div className="space-y-1.5 max-h-40 overflow-y-auto">
            {(telemetry.review_queue || []).length === 0 ? (
              <div className="text-xs text-emerald-400">Zero policy violations or ungrounded responses detected.</div>
            ) : (
              (telemetry.review_queue || []).map((item: Record<string, any>) => (
                <div key={item.message_id} className="p-2 rounded bg-amber-950/40 border border-amber-700/50 text-xs">
                  <div className="flex items-center gap-1 font-semibold text-amber-300">
                    <ShieldAlert className="w-3.5 h-3.5" /> {item.reason}
                  </div>
                  <div className="text-slate-300 mt-0.5 truncate">{item.preview}</div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Latest Automated Daily Management Report */}
      {latestReport && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-100">
                Latest Automated Daily Management Report ({latestReport.report_date})
              </h3>
              <p className="text-[11px] text-slate-400">
                Generated by: {latestReport.generated_by} • {new Date(latestReport.created_at).toLocaleString()}
              </p>
            </div>
            <button
              onClick={() => downloadMarkdown(latestReport)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 border border-slate-700"
            >
              <Download className="w-3.5 h-3.5" /> Export Markdown
            </button>
          </div>
          <pre className="whitespace-pre-wrap text-xs bg-slate-950 border border-slate-800 rounded-lg p-4 text-slate-200 leading-relaxed font-mono">
            {latestReport.summary_markdown}
          </pre>
        </div>
      )}
    </div>
  );
}
