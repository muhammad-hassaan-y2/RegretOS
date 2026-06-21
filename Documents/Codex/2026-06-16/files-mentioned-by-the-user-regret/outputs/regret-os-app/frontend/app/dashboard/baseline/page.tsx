"use client";

import { FormEvent, useEffect, useState } from "react";
import { Loader2, Save } from "lucide-react";
import { apiRequest, Baseline, BaselinePayload } from "@/lib/api";

type Draft = Record<keyof Omit<BaselinePayload, "overload_signals" | "calibration_answers">, string> & {
  overload_signals: string;
  calibration_note: string;
};

const initialDraft: Draft = {
  avg_sleep_hours: "",
  min_sleep_hours: "",
  current_open_commitments: "",
  weekly_deep_work_hours: "",
  weekly_creative_output_score: "",
  current_cognitive_load: "",
  stress_threshold: "",
  focus_threshold: "",
  overload_signals: "",
  calibration_note: "",
};

function toPayload(draft: Draft): BaselinePayload {
  return {
    avg_sleep_hours: Number(draft.avg_sleep_hours),
    min_sleep_hours: Number(draft.min_sleep_hours),
    current_open_commitments: Number(draft.current_open_commitments),
    weekly_deep_work_hours: Number(draft.weekly_deep_work_hours),
    weekly_creative_output_score: Number(draft.weekly_creative_output_score),
    current_cognitive_load: Number(draft.current_cognitive_load),
    stress_threshold: Number(draft.stress_threshold),
    focus_threshold: Number(draft.focus_threshold),
    overload_signals: draft.overload_signals.split(",").map((item) => item.trim()).filter(Boolean),
    calibration_answers: [
      { question_id: "self_pattern", answer: draft.calibration_note },
      { question_id: "sleep_baseline", answer: `Average ${draft.avg_sleep_hours}h, minimum ${draft.min_sleep_hours}h.` },
      { question_id: "commitment_load", answer: `${draft.current_open_commitments} open commitments.` },
    ],
  };
}

export default function BaselinePage() {
  const [draft, setDraft] = useState<Draft>(initialDraft);
  const [baseline, setBaseline] = useState<Baseline | null>(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<Baseline>("/baseline", { auth: true })
      .then((item) => {
        setBaseline(item);
        setDraft({
          avg_sleep_hours: String(item.avg_sleep_hours),
          min_sleep_hours: String(item.min_sleep_hours),
          current_open_commitments: String(item.current_open_commitments),
          weekly_deep_work_hours: String(item.weekly_deep_work_hours),
          weekly_creative_output_score: String(item.weekly_creative_output_score),
          current_cognitive_load: String(item.current_cognitive_load),
          stress_threshold: String(item.stress_threshold),
          focus_threshold: String(item.focus_threshold),
          overload_signals: item.overload_signals.join(", "),
          calibration_note: item.calibration_answers[0]?.answer || "",
        });
      })
      .catch(() => undefined);
  }, []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setMessage(null);
    try {
      const saved = await apiRequest<Baseline>("/baseline", {
        method: "POST",
        auth: true,
        body: toPayload(draft),
      });
      setBaseline(saved);
      setMessage("Baseline saved. Context Agent can now ground future simulations.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Baseline could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-5xl">
      <p className="text-sm font-semibold tracking-[0.22em] text-cyan-100 uppercase">Onboarding baseline</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-[-0.02em] text-white sm:text-5xl">Seed structural memory.</h1>
      <p className="mt-4 max-w-2xl leading-8 text-slate-400">
        This replaces raw form answers with a structured baseline the Context Agent can retrieve for every run.
      </p>

      <form onSubmit={onSubmit} className="glass-panel mt-8 grid gap-5 rounded-[2rem] p-6">
        <div className="grid gap-4 md:grid-cols-3">
          <NumberField label="Average sleep hours" placeholder="Example: 7" value={draft.avg_sleep_hours} min={0} max={14} onChange={(value) => setDraft((current) => ({ ...current, avg_sleep_hours: value }))} />
          <NumberField label="Minimum sleep hours" placeholder="Example: 5.5" value={draft.min_sleep_hours} min={0} max={14} onChange={(value) => setDraft((current) => ({ ...current, min_sleep_hours: value }))} />
          <NumberField label="Open commitments" placeholder="Example: 4" value={draft.current_open_commitments} min={0} max={80} onChange={(value) => setDraft((current) => ({ ...current, current_open_commitments: value }))} />
          <NumberField label="Deep work hours/week" placeholder="Example: 12" value={draft.weekly_deep_work_hours} min={0} max={100} onChange={(value) => setDraft((current) => ({ ...current, weekly_deep_work_hours: value }))} />
          <NumberField label="Creative output 1-10" placeholder="Example: 6" value={draft.weekly_creative_output_score} min={1} max={10} onChange={(value) => setDraft((current) => ({ ...current, weekly_creative_output_score: value }))} />
          <NumberField label="Cognitive load 0-100" placeholder="Example: 65" value={draft.current_cognitive_load} min={0} max={100} onChange={(value) => setDraft((current) => ({ ...current, current_cognitive_load: value }))} />
          <NumberField label="Stress threshold" placeholder="Example: 7" value={draft.stress_threshold} min={1} max={10} onChange={(value) => setDraft((current) => ({ ...current, stress_threshold: value }))} />
          <NumberField label="Focus floor" placeholder="Example: 5" value={draft.focus_threshold} min={1} max={10} onChange={(value) => setDraft((current) => ({ ...current, focus_threshold: value }))} />
        </div>

        <label className="grid gap-2 text-sm font-medium text-slate-300">
          Overload signals
          <input required value={draft.overload_signals} placeholder="Example: late replies, missed workouts, poor sleep" onChange={(event) => setDraft((current) => ({ ...current, overload_signals: event.target.value }))} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50 placeholder:text-slate-600" />
        </label>
        <label className="grid gap-2 text-sm font-medium text-slate-300">
          Calibration note
          <textarea required rows={4} value={draft.calibration_note} placeholder="Tell Regret OS when you usually feel overloaded or regret commitments." onChange={(event) => setDraft((current) => ({ ...current, calibration_note: event.target.value }))} className="resize-none rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50 placeholder:text-slate-600" />
        </label>

        {message && <p className="rounded-2xl border border-cyan-300/20 bg-cyan-300/10 px-4 py-3 text-sm text-cyan-100">{message}</p>}
        <button className="inline-flex w-fit items-center gap-2 rounded-full bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200" disabled={saving}>
          {saving ? <Loader2 className="animate-spin" size={18} /> : <Save size={18} />}
          {baseline ? "Update baseline" : "Save baseline"}
        </button>
      </form>
    </div>
  );
}

function NumberField({ label, placeholder, value, min, max, onChange }: { label: string; placeholder: string; value: string; min: number; max: number; onChange: (value: string) => void }) {
  return (
    <label className="grid gap-2 text-sm font-medium text-slate-300">
      {label}
      <input required type="number" min={min} max={max} step="0.1" value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50 placeholder:text-slate-600" />
    </label>
  );
}
