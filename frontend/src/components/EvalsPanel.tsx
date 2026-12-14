"use client";

import React, { useEffect, useState } from "react";
import { BookOpen, CheckCircle2, Play, XCircle } from "lucide-react";
import { api } from "@/lib/api";
import type { EvalRun, ProviderMode } from "@/types";

export default function EvalsPanel() {
  const [runs, setRuns] = useState<EvalRun[]>([]);
  const [knowledge, setKnowledge] = useState<{ documents: Array<Record<string, any>>; pricing_plans: Record<string, any> } | null>(null);
  const [providerMode, setProviderMode] = useState<ProviderMode>("auto");
  const [running, setRunning] = useState(false);

  const loadAll = async () => {
    const [r, kb] = await Promise.all([api.listEvalRuns(), api.getKnowledge()]);
    setRuns(r);
    setKnowledge(kb);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleRunEval = async () => {
    setRunning(true);
    try {
      await api.runEvalSuite(providerMode);
      await loadAll();
    } finally {
      setRunning(false);
    }
  };

  const latest = runs[0];

  return (
    <div className="space-y-4">
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-100">AI Evaluation Framework & Reliability Suite</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Automated regression suite testing all 7 mandatory business edge cases, grounding accuracy, hallucination rate, and API failure recovery.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={providerMode}
            onChange={(e) => setProviderMode(e.target.value as ProviderMode)}
            className="text-xs bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-2 text-slate-200"
          >
            <option value="auto">Auto Router</option>
            <option value="groq">Groq (Llama 3.3 70B)</option>
            <option value="ollama">Ollama (Local Open-Source)</option>
            <option value="resilient_fallback">Grounded Fallback Engine</option>
          </select>
          <button
            disabled={running}
            onClick={handleRunEval}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" /> {running ? "Running 7 Scenarios..." : "Run 7-Scenario Eval Suite"}
          </button>
        </div>
      </div>

      {latest && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-100">{latest.run_name}</h3>
            <div className="flex gap-3 text-xs">
              <span className="text-emerald-400 font-semibold">
                Passed: {latest.passed_cases} / {latest.total_cases}
              </span>
              <span className="text-cyan-400">Avg Latency: {latest.avg_latency_ms} ms</span>
              <span className="text-indigo-300">Grounding: {(latest.avg_grounded_score * 100).toFixed(1)}%</span>
              <span className="text-amber-300">Hallucination Rate: {(latest.hallucination_rate * 100).toFixed(1)}%</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {latest.results.map((c) => (
              <div
                key={c.case_id}
                className={`p-3 rounded-lg border text-xs space-y-1.5 ${
                  c.passed ? "bg-slate-950 border-emerald-800/50" : "bg-rose-950/30 border-rose-700/60"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-100 flex items-center gap-1.5">
                    {c.passed ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-400" />
                    )}
                    {c.name}
                  </span>
                  <span className="text-[11px] text-slate-400">
                    {c.provider_used} • {c.latency_ms} ms
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {c.checks.map((chk) => (
                    <span
                      key={chk.name}
                      className={`px-1.5 py-0.5 rounded text-[10px] ${
                        chk.passed ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/20 text-rose-300"
                      }`}
                    >
                      {chk.name}: {chk.passed ? "PASS" : "FAIL"}
                    </span>
                  ))}
                </div>
                <p className="text-slate-400 leading-relaxed">{c.reply_preview}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Grounded CredResolve Knowledge Catalog */}
      {knowledge && (
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-indigo-400" /> Grounded CredResolve Knowledge Base ({knowledge.documents.length} Docs)
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {knowledge.documents.map((doc) => (
              <div key={doc.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-200">{doc.title}</span>
                  <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-slate-800 text-indigo-300">
                    {doc.category}
                  </span>
                </div>
                <p className="text-slate-400 line-clamp-4">{doc.content}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
