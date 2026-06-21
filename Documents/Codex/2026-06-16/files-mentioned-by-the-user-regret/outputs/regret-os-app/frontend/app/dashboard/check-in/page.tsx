"use client";

import { FormEvent, useState } from "react";
import { Activity, Loader2 } from "lucide-react";
import { apiRequest, DailySignal, DailySignalPayload } from "@/lib/api";

function today() {
  return new Date().toISOString().slice(0, 10);
}

export default function CheckInPage() {
  const [draft, setDraft] = useState({
    signal_date: today(),
    sleep_hours: "",
    tasks_completed: "",
    tasks_planned: "",
    mood: "",
    open_commitments: "",
    stress_level: "",
    focus_level: "",
    free_text: "",
  });
  const [result, setResult] = useState<DailySignal | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function payload(): DailySignalPayload {
    return {
      signal_date: draft.signal_date,
      sleep_hours: Number(draft.sleep_hours),
      tasks_completed: Number(draft.tasks_completed),
      tasks_planned: Number(draft.tasks_planned),
      mood: Number(draft.mood),
      open_commitments: Number(draft.open_commitments),
      stress_level: Number(draft.stress_level),
      focus_level: Number(draft.focus_level),
      free_text: draft.free_text,
    };
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const saved = await apiRequest<DailySignal>("/signals", {
        method: "POST",
        auth: true,
        body: payload(),
      });
      setResult(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Check-in could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto grid max-w-6xl gap-6 lg:grid-cols-[0.9fr_1.1fr]">
      <section>
        <p className="text-sm font-semibold tracking-[0.22em] text-cyan-100 uppercase">Daily signal</p>
        <h1 className="mt-3 text-3xl font-semibold tracking-[-0.02em] text-white sm:text-5xl">Log the day honestly.</h1>
        <p className="mt-4 leading-8 text-slate-400">
          The Drift Detector compares this signal to your baseline and rolling trend before changing the dashboard.
        </p>

        <form onSubmit={onSubmit} className="glass-panel mt-8 grid gap-4 rounded-[2rem] p-6">
          <label className="grid gap-2 text-sm font-medium text-slate-300">
            Date
            <input type="date" value={draft.signal_date} onChange={(event) => setDraft((current) => ({ ...current, signal_date: event.target.value }))} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50" />
          </label>
          <div className="grid gap-4 sm:grid-cols-2">
            <NumberField label="Sleep hours" placeholder="Example: 7" value={draft.sleep_hours} min={0} max={14} step={0.1} onChange={(value) => setDraft((current) => ({ ...current, sleep_hours: value }))} />
            <NumberField label="Open commitments" placeholder="Example: 5" value={draft.open_commitments} min={0} max={80} step={1} onChange={(value) => setDraft((current) => ({ ...current, open_commitments: value }))} />
            <NumberField label="Tasks completed" placeholder="Example: 3" value={draft.tasks_completed} min={0} max={80} step={1} onChange={(value) => setDraft((current) => ({ ...current, tasks_completed: value }))} />
            <NumberField label="Tasks planned" placeholder="Example: 6" value={draft.tasks_planned} min={0} max={80} step={1} onChange={(value) => setDraft((current) => ({ ...current, tasks_planned: value }))} />
            <NumberField label="Mood 1-5" placeholder="Example: 3" value={draft.mood} min={1} max={5} step={1} onChange={(value) => setDraft((current) => ({ ...current, mood: value }))} />
            <NumberField label="Stress 1-10" placeholder="Example: 6" value={draft.stress_level} min={1} max={10} step={1} onChange={(value) => setDraft((current) => ({ ...current, stress_level: value }))} />
            <NumberField label="Focus 1-10" placeholder="Example: 5" value={draft.focus_level} min={1} max={10} step={1} onChange={(value) => setDraft((current) => ({ ...current, focus_level: value }))} />
          </div>
          <label className="grid gap-2 text-sm font-medium text-slate-300">
            Optional note
            <textarea rows={4} value={draft.free_text} onChange={(event) => setDraft((current) => ({ ...current, free_text: event.target.value }))} className="resize-none rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50" placeholder="What changed today?" />
          </label>
          {error && <p className="rounded-2xl border border-rose-300/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">{error}</p>}
          <button disabled={saving} className="inline-flex w-fit items-center gap-2 rounded-full bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200">
            {saving ? <Loader2 className="animate-spin" size={18} /> : <Activity size={18} />}
            Save check-in
          </button>
        </form>
      </section>

      <section className="glass-panel rounded-[2rem] p-6">
        <h2 className="text-xl font-semibold text-white">Drift result</h2>
        {result ? (
          <div className="mt-6 grid gap-5">
            <div className="rounded-3xl border border-cyan-300/20 bg-cyan-300/10 p-5">
              <p className="text-sm font-semibold tracking-[0.18em] text-cyan-100 uppercase">Flag</p>
              <p className="mt-3 text-4xl font-semibold capitalize text-white">{result.drift_flag}</p>
              <p className="mt-4 leading-7 text-slate-300">{result.drift_reasoning}</p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {Object.entries(result.trend_summary).map(([key, value]) => (
                <div key={key} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
                  <p className="text-xs text-slate-500">{key.replaceAll("_", " ")}</p>
                  <p className="mt-2 font-semibold text-white">{String(value)}</p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="mt-6 rounded-3xl border border-dashed border-white/15 bg-white/[0.035] p-8 text-center text-slate-400">
            Save a check-in to see whether the Drift Detector marks the day as ok, caution, or danger.
          </div>
        )}
      </section>
    </div>
  );
}

function NumberField({ label, placeholder, value, min, max, step, onChange }: { label: string; placeholder: string; value: string; min: number; max: number; step: number; onChange: (value: string) => void }) {
  return (
    <label className="grid gap-2 text-sm font-medium text-slate-300">
      {label}
      <input required type="number" min={min} max={max} step={step} value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50 placeholder:text-slate-600" />
    </label>
  );
}
