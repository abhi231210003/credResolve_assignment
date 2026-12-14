"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Activity, BarChart3, Bot, CheckCircle2, Clock, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import type { Lead } from "@/types";
import SalesWorkspace from "@/components/SalesWorkspace";
import FollowupPanel from "@/components/FollowupPanel";
import ReportingPanel from "@/components/ReportingPanel";
import EvalsPanel from "@/components/EvalsPanel";

type TabId = "workspace" | "followups" | "reporting" | "evals";

export default function HomePage() {
  const [tab, setTab] = useState<TabId>("workspace");
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLeadId, setSelectedLeadId] = useState<string>("");
  const [health, setHealth] = useState<Record<string, any> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refreshLeads = useCallback(async () => {
    try {
      const [lData, hData] = await Promise.all([api.listLeads(), api.health()]);
      setLeads(lData);
      setHealth(hData);
      setSelectedLeadId((prev) => prev || lData[0]?.id || "");
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to connect to backend API");
    }
  }, []);

  useEffect(() => {
    refreshLeads();
  }, [refreshLeads]);

  const tabs: Array<{ id: TabId; label: string; icon: React.ReactNode }> = [
    { id: "workspace", label: "Live AI Sales Workspace", icon: <Bot className="w-4 h-4" /> },
    { id: "followups", label: "Autonomous Follow-Ups", icon: <Clock className="w-4 h-4" /> },
    { id: "reporting", label: "BI & Daily Reports", icon: <BarChart3 className="w-4 h-4" /> },
    { id: "evals", label: "Evals & Knowledge", icon: <ShieldCheck className="w-4 h-4" /> },
  ];

  const groqReady = Boolean(health?.providers?.groq?.configured);
  const ollamaReady = Boolean(health?.providers?.ollama?.reachable);

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Navbar */}
      <header className="border-b border-slate-800 bg-slate-950/90 backdrop-blur sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-white text-sm">
              CR
            </div>
            <div>
              <h1 className="text-sm sm:text-base font-bold text-slate-100">
                CredResolve AI Sales Agent & Revenue Intelligence OS
              </h1>
              <p className="text-[11px] text-slate-400">
                Aayudh • Aastra • Chakra • RBI-Compliant End-to-End B2B Lender Sales Engine
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-full border ${
                groqReady
                  ? "bg-emerald-950/60 border-emerald-700 text-emerald-300"
                  : "bg-slate-900 border-slate-700 text-slate-400"
              }`}
            >
              <Activity className="w-3 h-3" /> Groq: {groqReady ? "Connected" : "No Key (Fallback Active)"}
            </span>
            <span
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-full border ${
                ollamaReady
                  ? "bg-emerald-950/60 border-emerald-700 text-emerald-300"
                  : "bg-slate-900 border-slate-700 text-slate-400"
              }`}
            >
              <CheckCircle2 className="w-3 h-3" /> Ollama: {ollamaReady ? "Online" : "Offline"}
            </span>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="max-w-7xl mx-auto px-4 flex gap-1 overflow-x-auto">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`inline-flex items-center gap-1.5 px-4 py-2.5 text-xs font-medium border-b-2 transition whitespace-nowrap ${
                tab === t.id
                  ? "border-indigo-500 text-indigo-300 bg-indigo-950/30"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              {t.icon}
              {t.label}
            </button>
          ))}
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl w-full mx-auto px-4 py-5 flex-1">
        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-950/60 border border-rose-700 text-xs text-rose-200">
            Backend connection warning: {error}. Make sure FastAPI is running on port 8000.
          </div>
        )}

        {tab === "workspace" && (
          <SalesWorkspace
            leads={leads}
            selectedLeadId={selectedLeadId}
            onSelectLead={setSelectedLeadId}
            onRefreshLeads={refreshLeads}
          />
        )}
        {tab === "followups" && <FollowupPanel leads={leads} onRefreshLeads={refreshLeads} />}
        {tab === "reporting" && <ReportingPanel />}
        {tab === "evals" && <EvalsPanel />}
      </main>
    </div>
  );
}
