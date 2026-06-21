"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Activity, ArrowRight, BrainCircuit, Files, GitBranch, Sparkles } from "lucide-react";
import { apiRequest, DashboardMemory, Trajectory } from "@/lib/api";
import { EmptyState, StatCard } from "@/components/dashboard/dashboard-ui";

export default function DashboardPage() {
  const [memory, setMemory] = useState<DashboardMemory | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<DashboardMemory>("/dashboard/memory", { auth: true })
      .then(setMemory)
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load memory dashboard."))
      .finally(() => setLoading(false));
  }, []);

  const activeDecision = memory?.active_decision;
  const realistic = useMemo(
    () => activeDecision?.trajectories.filter((item) => item.track === "realistic") || [],
    [activeDecision],
  );
  const drift = memory?.drift_flag || "ok";

  return (
    <div className="mx-auto max-w-6xl">
      <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold tracking-[0.22em] text-cyan-100 uppercase">Regret OS</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-[-0.02em] text-white sm:text-5xl">Your futures cockpit.</h1>
          <p className="mt-4 max-w-2xl leading-8 text-slate-400">
            Regret OS tracks your baseline, live signals, active projections, and model calibration in one place.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link href="/dashboard/check-in" className="inline-flex items-center justify-center gap-2 rounded-full border border-white/10 bg-white/[0.06] px-5 py-3 font-semibold text-white transition hover:bg-white/[0.1]">
            <Activity size={18} />
            Check in
          </Link>
          <Link href="/dashboard/simulate" className="inline-flex items-center justify-center gap-2 rounded-full bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200">
            New simulation
            <ArrowRight size={18} />
          </Link>
        </div>
      </div>

      {error && <p className="mt-6 rounded-2xl border border-rose-300/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">{error}</p>}

      <div className="mt-8 grid gap-4 md:grid-cols-4">
        <StatCard label="Drift" value={loading ? "..." : drift} helper={memory?.latest_signal?.drift_reasoning || "Latest signal status"} icon="stress" />
        <StatCard label="Open commitments" value={memory?.baseline ? String(memory.baseline.current_open_commitments) : "--"} helper="Structural baseline" icon="count" />
        <StatCard label="Sleep baseline" value={memory?.baseline ? `${memory.baseline.avg_sleep_hours}h` : "--"} helper="Average calibrated sleep" icon="sleep" />
        <StatCard label="Memory docs" value={memory ? String(memory.recent_memory_attachments.length) : "--"} helper="Vector context" icon="score" />
      </div>

      <div className="mt-8 grid gap-5 lg:grid-cols-[1.15fr_0.85fr]">
        <section className="glass-panel rounded-[2rem] p-6">
          <div className="flex items-center justify-between gap-4">
            <h2 className="text-xl font-semibold text-white">Active projection</h2>
            {activeDecision && <span className="rounded-full border border-white/10 bg-white/[0.06] px-3 py-1 text-xs font-semibold text-slate-300">{activeDecision.status}</span>}
          </div>
          {activeDecision ? (
            <div className="mt-5 grid gap-5">
              <div>
                <h3 className="text-2xl font-semibold text-white">{activeDecision.title}</h3>
                <p className="mt-3 leading-7 text-slate-400">{activeDecision.prompt}</p>
                <p className="mt-3 text-sm text-cyan-100">
                  Human choice: {activeDecision.selected_option ? `Option ${activeDecision.selected_option}` : "not recorded yet"}
                </p>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                {realistic.map((trajectory) => (
                  <TrajectoryCard key={trajectory.id} trajectory={trajectory} />
                ))}
              </div>
            </div>
          ) : (
            <EmptyState title="No active projection" text="Create a two-option simulation to generate optimistic, realistic, and risky tracks." />
          )}
        </section>

        <section className="grid gap-5">
          <article className="glass-panel rounded-[2rem] p-6">
            <div className="flex items-center gap-3">
              <BrainCircuit className="text-cyan-100" size={22} />
              <h2 className="text-xl font-semibold text-white">Reflective insight</h2>
            </div>
            {memory?.reflective_insight ? (
              <p className="mt-4 leading-7 text-slate-300">{memory.reflective_insight.insight}</p>
            ) : (
              <p className="mt-4 leading-7 text-slate-400">Record an outcome after a decision and Regret OS will update a standing insight instead of appending noise.</p>
            )}
          </article>

          <article className="glass-panel rounded-[2rem] p-6">
            <div className="flex items-center gap-3">
              <Files className="text-cyan-100" size={22} />
              <h2 className="text-xl font-semibold text-white">Recent memory</h2>
            </div>
            <div className="mt-5 grid gap-3">
              {(memory?.recent_memory_attachments || []).slice(0, 3).map((item) => (
                <div key={item.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="flex items-center justify-between gap-3">
                    <p className="font-semibold text-white">{item.title}</p>
                    <span className="rounded-full border border-white/10 bg-white/[0.05] px-2.5 py-1 text-xs text-slate-300">{item.source_type}</span>
                  </div>
                  <p className="mt-2 line-clamp-2 text-sm leading-6 text-slate-400">{item.content_text}</p>
                </div>
              ))}
              {!loading && !memory?.recent_memory_attachments.length && <p className="text-sm text-slate-400">Attached context appears here after ingestion.</p>}
            </div>
          </article>

          <article className="glass-panel rounded-[2rem] p-6">
            <div className="flex items-center gap-3">
              <GitBranch className="text-cyan-100" size={22} />
              <h2 className="text-xl font-semibold text-white">Recent agent trace</h2>
            </div>
            <div className="mt-5 grid gap-3">
              {(memory?.recent_agent_runs || []).slice(0, 4).map((run) => (
                <div key={run.id} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <div className="flex items-center justify-between gap-3">
                    <p className="font-semibold text-white">{run.trigger_type.replaceAll("_", " ")}</p>
                    <Sparkles className="text-cyan-100" size={16} />
                  </div>
                  <p className="mt-2 text-sm text-slate-500">{new Date(run.created_at).toLocaleString()}</p>
                  <p className="mt-2 text-sm text-slate-400">{run.pipeline_trace.length} agent step(s)</p>
                </div>
              ))}
              {!loading && !memory?.recent_agent_runs.length && <p className="text-sm text-slate-400">Agent traces appear after check-ins or simulations.</p>}
            </div>
          </article>
        </section>
      </div>
    </div>
  );
}

function TrajectoryCard({ trajectory }: { trajectory: Trajectory }) {
  const weekTwo = trajectory.weeks[1] || trajectory.weeks[0];
  return (
    <article className="rounded-3xl border border-white/10 bg-white/[0.045] p-5">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold tracking-[0.16em] text-cyan-100 uppercase">Option {trajectory.option_key}</p>
          <h3 className="mt-2 text-lg font-semibold text-white">{trajectory.option_label}</h3>
        </div>
        <span className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-3 py-1 text-sm font-semibold text-cyan-100">{trajectory.confidence_score}%</span>
      </div>
      <p className="mt-4 text-sm leading-6 text-slate-300">{trajectory.insight}</p>
      {weekTwo && (
        <div className="mt-5 grid grid-cols-2 gap-3 text-sm">
          <Metric label="Week 2 sleep" value={`${weekTwo.sleep}h`} />
          <Metric label="Energy" value={String(weekTwo.energy)} />
          <Metric label="Commitments" value={String(weekTwo.commitments)} />
          <Metric label="Deep work" value={`${weekTwo.deep_work}h`} />
        </div>
      )}
    </article>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-slate-950/50 p-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 font-semibold text-white">{value}</p>
    </div>
  );
}
