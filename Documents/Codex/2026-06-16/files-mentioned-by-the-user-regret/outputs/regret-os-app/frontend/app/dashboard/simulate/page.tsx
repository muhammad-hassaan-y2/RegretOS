"use client";

import { FormEvent, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, CalendarDays, CheckCircle2, GitCompareArrows, Loader2, Plus, Save, X } from "lucide-react";
import { apiRequest, Decision, DecisionPayload, Trajectory } from "@/lib/api";

type Draft = {
  title: string;
  prompt: string;
  category: string;
  option_a_label: string;
  option_a_description: string;
  option_a_weekly_hours: string;
  option_b_label: string;
  option_b_description: string;
  option_b_weekly_hours: string;
  deadline: string;
};

const initialDraft: Draft = {
  title: "",
  prompt: "",
  category: "",
  option_a_label: "",
  option_a_description: "",
  option_a_weekly_hours: "",
  option_b_label: "",
  option_b_description: "",
  option_b_weekly_hours: "",
  deadline: "",
};

function toPayload(draft: Draft): DecisionPayload {
  return {
    title: draft.title.trim(),
    prompt: draft.prompt.trim(),
    category: draft.category.trim(),
    option_a_label: draft.option_a_label.trim(),
    option_a_description: draft.option_a_description.trim(),
    option_a_weekly_hours: Number(draft.option_a_weekly_hours),
    option_b_label: draft.option_b_label.trim(),
    option_b_description: draft.option_b_description.trim(),
    option_b_weekly_hours: Number(draft.option_b_weekly_hours),
    deadline: draft.deadline || null,
  };
}

export default function SimulatePage() {
  const [draft, setDraft] = useState<Draft>(initialDraft);
  const [decision, setDecision] = useState<Decision | null>(null);
  const [loading, setLoading] = useState(false);
  const [choosing, setChoosing] = useState<"A" | "B" | null>(null);
  const [editingOption, setEditingOption] = useState<"A" | "B" | null>(null);
  const [showOutcome, setShowOutcome] = useState(false);
  const [outcomeDraft, setOutcomeDraft] = useState({
    actual_outcome: "",
    regret_level: "",
    sleep_impact: "",
    stress_impact: "",
    what_happened: "",
    recorded_after_days: "",
  });
  const [savingOutcome, setSavingOutcome] = useState(false);
  const [outcomeMessage, setOutcomeMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const grouped = useMemo(() => groupTrajectories(decision?.trajectories || []), [decision]);
  const formReady = useMemo(() => {
    return Boolean(
      draft.title.trim().length >= 3 &&
        draft.prompt.trim().length >= 10 &&
        draft.category.trim().length >= 2 &&
        draft.option_a_label.trim() &&
        draft.option_a_description.trim().length >= 5 &&
        draft.option_a_weekly_hours.trim() &&
        Number(draft.option_a_weekly_hours) >= 0 &&
        draft.option_b_label.trim() &&
        draft.option_b_description.trim().length >= 5 &&
        draft.option_b_weekly_hours.trim() &&
        Number(draft.option_b_weekly_hours) >= 0 &&
        draft.option_a_label.trim().toLowerCase() !== draft.option_b_label.trim().toLowerCase(),
    );
  }, [draft]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const saved = await apiRequest<Decision>("/decisions", {
        method: "POST",
        auth: true,
        body: toPayload(draft),
      });
      setDecision(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed.");
    } finally {
      setLoading(false);
    }
  }

  async function recordChoice(option: "A" | "B") {
    if (!decision) {
      return;
    }
    setChoosing(option);
    setError(null);
    try {
      const updated = await apiRequest<Decision>(`/decisions/${decision.id}/choice`, {
        method: "POST",
        auth: true,
        body: { selected_option: option },
      });
      setDecision(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Choice could not be recorded.");
    } finally {
      setChoosing(null);
    }
  }

  async function recordOutcome(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!decision) {
      return;
    }
    setSavingOutcome(true);
    setOutcomeMessage(null);
    try {
      await apiRequest(`/decisions/${decision.id}/outcome`, {
        method: "POST",
        auth: true,
        body: {
          actual_outcome: outcomeDraft.actual_outcome,
          regret_level: Number(outcomeDraft.regret_level),
          sleep_impact: Number(outcomeDraft.sleep_impact),
          stress_impact: Number(outcomeDraft.stress_impact),
          what_happened: outcomeDraft.what_happened,
          recorded_after_days: Number(outcomeDraft.recorded_after_days || 14),
        },
      });
      setOutcomeMessage("Outcome saved. Meta-insight updated.");
    } catch (err) {
      setOutcomeMessage(err instanceof Error ? err.message : "Outcome could not be saved.");
    } finally {
      setSavingOutcome(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl">
      <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold tracking-[0.2em] text-cyan-100 uppercase">Simulator</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-[-0.02em] text-white sm:text-5xl">Compare two futures.</h1>
          <p className="mt-4 max-w-2xl leading-8 text-slate-400">
            Write the decision once, define two options, and Regret OS simulates optimistic, realistic, and risky tracks.
          </p>
        </div>
        {decision && (
          <button onClick={() => setDecision(null)} className="inline-flex items-center justify-center gap-2 rounded-full border border-white/10 bg-white/[0.06] px-5 py-3 font-semibold text-white transition hover:bg-white/[0.1]">
            <Plus size={18} />
            New
          </button>
        )}
      </div>

      <div className="mt-8 grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
        <form onSubmit={onSubmit} className="glass-panel rounded-[1.5rem] p-5 sm:p-6">
          <div className="flex items-center justify-between gap-4">
            <h2 className="text-xl font-semibold text-white">Decision input</h2>
            <span className="rounded-full border border-white/10 bg-white/[0.05] px-3 py-1 text-xs font-semibold text-slate-400">2 options</span>
          </div>

          <div className="mt-5 grid gap-4">
            <Field label="Title" placeholder="Join another hackathon this month" value={draft.title} onChange={(value) => setDraft((current) => ({ ...current, title: value }))} />
            <TextField label="What are you deciding?" placeholder="Describe the tradeoff, pressure, and why it matters." value={draft.prompt} onChange={(value) => setDraft((current) => ({ ...current, prompt: value }))} />

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Category" placeholder="workload, rest, commitment" value={draft.category} onChange={(value) => setDraft((current) => ({ ...current, category: value }))} />
              <label className="grid gap-2 text-sm font-medium text-slate-300">
                Deadline
                <span className="relative">
                  <CalendarDays className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" size={16} />
                  <input type="date" value={draft.deadline} onChange={(event) => setDraft((current) => ({ ...current, deadline: event.target.value }))} className="h-11 w-full rounded-xl border border-white/10 bg-slate-950/80 pr-3 pl-10 text-white outline-none focus:border-cyan-300/50" />
                </span>
              </label>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <OptionCompactCard
                option="A"
                label={draft.option_a_label}
                description={draft.option_a_description}
                hours={draft.option_a_weekly_hours}
                onEdit={() => setEditingOption("A")}
              />
              <OptionCompactCard
                option="B"
                label={draft.option_b_label}
                description={draft.option_b_description}
                hours={draft.option_b_weekly_hours}
                onEdit={() => setEditingOption("B")}
              />
            </div>
            <p className="text-xs leading-5 text-slate-500">Option details open in a focused editor so the decision screen stays short and presentable.</p>
          </div>

          {error && (
            <div className="mt-5 rounded-xl border border-rose-300/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">
              {error} {error.toLowerCase().includes("baseline") && <Link className="font-semibold text-white underline" href="/dashboard/baseline">Create baseline</Link>}
            </div>
          )}

          <button disabled={loading || !formReady} className="mt-5 inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-cyan-300 px-5 font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-50">
            {loading ? <Loader2 className="animate-spin" size={18} /> : <GitCompareArrows size={18} />}
            {formReady ? "Simulate futures" : "Complete both options"}
          </button>
        </form>

        <section className="glass-panel rounded-[1.5rem] p-5 sm:p-6">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-xl font-semibold text-white">Future preview</h2>
              <p className="mt-2 text-sm text-slate-400">Equal-weight options. The system does not pick for you.</p>
            </div>
            {decision && <span className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-3 py-1 text-xs font-semibold text-cyan-100">{decision.trajectories.length} tracks</span>}
          </div>

          {!decision ? (
            <div className="mt-6 grid min-h-[34rem] place-items-center rounded-2xl border border-dashed border-white/15 bg-white/[0.03] p-8 text-center">
              <div>
                <GitCompareArrows className="mx-auto text-cyan-100" size={34} />
                <h3 className="mt-5 text-xl font-semibold text-white">No simulation yet</h3>
                <p className="mx-auto mt-3 max-w-sm leading-7 text-slate-400">Fill the form and Regret OS will produce six trajectories across both choices.</p>
              </div>
            </div>
          ) : (
            <div className="mt-6 grid gap-5">
              <ContextStrip decision={decision} />
              <div className="grid gap-4 lg:grid-cols-2">
                <OptionResult option="A" label={decision.option_a_label} tracks={grouped.A} selected={decision.selected_option} choosing={choosing} onChoose={recordChoice} />
                <OptionResult option="B" label={decision.option_b_label} tracks={grouped.B} selected={decision.selected_option} choosing={choosing} onChoose={recordChoice} />
              </div>

              <section className="rounded-2xl border border-white/10 bg-white/[0.035] p-4">
                <button type="button" onClick={() => setShowOutcome((value) => !value)} className="flex w-full items-center justify-between gap-4 text-left">
                  <span>
                    <span className="block font-semibold text-white">Outcome follow-up</span>
                    <span className="mt-1 block text-sm text-slate-500">Save actual result after the decision plays out.</span>
                  </span>
                  <ArrowRight className={`text-slate-400 transition ${showOutcome ? "rotate-90" : ""}`} size={18} />
                </button>
                {showOutcome && (
                  <OutcomeForm
                    draft={outcomeDraft}
                    saving={savingOutcome}
                    message={outcomeMessage}
                    onSubmit={recordOutcome}
                    onChange={(value) => setOutcomeDraft((current) => ({ ...current, ...value }))}
                  />
                )}
              </section>
            </div>
          )}
        </section>
      </div>

      {editingOption && (
        <OptionEditorModal
          option={editingOption}
          label={editingOption === "A" ? draft.option_a_label : draft.option_b_label}
          description={editingOption === "A" ? draft.option_a_description : draft.option_b_description}
          hours={editingOption === "A" ? draft.option_a_weekly_hours : draft.option_b_weekly_hours}
          onClose={() => setEditingOption(null)}
          onLabel={(value) => setDraft((current) => (editingOption === "A" ? { ...current, option_a_label: value } : { ...current, option_b_label: value }))}
          onDescription={(value) => setDraft((current) => (editingOption === "A" ? { ...current, option_a_description: value } : { ...current, option_b_description: value }))}
          onHours={(value) => setDraft((current) => (editingOption === "A" ? { ...current, option_a_weekly_hours: value } : { ...current, option_b_weekly_hours: value }))}
        />
      )}
    </div>
  );
}

function Field({ label, placeholder, value, onChange }: { label: string; placeholder: string; value: string; onChange: (value: string) => void }) {
  return (
    <label className="grid gap-2 text-sm font-medium text-slate-300">
      {label}
      <input required value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} className="h-11 rounded-xl border border-white/10 bg-slate-950/80 px-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/50" />
    </label>
  );
}

function TextField({ label, placeholder, value, onChange }: { label: string; placeholder: string; value: string; onChange: (value: string) => void }) {
  return (
    <label className="grid gap-2 text-sm font-medium text-slate-300">
      {label}
      <textarea required rows={4} value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} className="resize-none rounded-xl border border-white/10 bg-slate-950/80 px-3 py-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/50" />
    </label>
  );
}

function OptionCompactCard({
  option,
  label,
  description,
  hours,
  onEdit,
}: {
  option: "A" | "B";
  label: string;
  description: string;
  hours: string;
  onEdit: () => void;
}) {
  const complete = label.trim() && description.trim().length >= 5 && hours.trim() && Number(hours) >= 0;

  return (
    <button type="button" onClick={onEdit} className="rounded-2xl border border-white/10 bg-white/[0.035] p-4 text-left transition hover:border-cyan-300/30 hover:bg-white/[0.055]">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold tracking-[0.16em] text-cyan-100 uppercase">Option {option}</p>
          <h3 className="mt-2 line-clamp-1 text-lg font-semibold text-white">{label || (option === "A" ? "Accept / join" : "Delay / reduce")}</h3>
        </div>
        <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${complete ? "border border-cyan-300/20 bg-cyan-300/10 text-cyan-100" : "border border-amber-300/20 bg-amber-300/10 text-amber-100"}`}>
          {complete ? "Ready" : "Edit"}
        </span>
      </div>
      <p className="mt-3 line-clamp-2 min-h-10 text-sm leading-5 text-slate-400">{description || `Add the real consequence of option ${option}.`}</p>
      <div className="mt-4 flex items-center justify-between gap-3 text-sm">
        <span className="text-slate-500">Weekly load</span>
        <span className="font-semibold text-white">{hours ? `${hours}h` : "--"}</span>
      </div>
    </button>
  );
}

function OptionEditorModal({
  option,
  label,
  description,
  hours,
  onClose,
  onLabel,
  onDescription,
  onHours,
}: {
  option: "A" | "B";
  label: string;
  description: string;
  hours: string;
  onClose: () => void;
  onLabel: (value: string) => void;
  onDescription: (value: string) => void;
  onHours: (value: string) => void;
}) {
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/78 px-4 py-6 backdrop-blur-md">
      <div className="glass-panel w-full max-w-xl rounded-[1.5rem] p-5 shadow-2xl sm:p-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-semibold tracking-[0.18em] text-cyan-100 uppercase">Option {option}</p>
            <h2 className="mt-2 text-2xl font-semibold text-white">Edit future path</h2>
          </div>
          <button type="button" onClick={onClose} className="grid h-10 w-10 place-items-center rounded-xl border border-white/10 bg-white/[0.04] text-slate-300 transition hover:text-white" aria-label="Close option editor">
            <X size={18} />
          </button>
        </div>
        <div className="mt-5 grid gap-4">
          <Field label="Label" placeholder={option === "A" ? "Join now" : "Delay or reduce"} value={label} onChange={onLabel} />
          <TextField label="Description" placeholder={`What happens if you choose option ${option}? Include tradeoffs, workload, and pressure.`} value={description} onChange={onDescription} />
          <label className="grid gap-2 text-sm font-medium text-slate-300">
            Weekly hours
            <input required type="number" min={0} max={80} step={0.5} value={hours} placeholder="0-80" onChange={(event) => onHours(event.target.value)} className="h-11 rounded-xl border border-white/10 bg-slate-950/80 px-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/50" />
          </label>
        </div>
        <button type="button" onClick={onClose} className="mt-5 inline-flex h-11 w-full items-center justify-center rounded-xl bg-cyan-300 px-4 text-sm font-semibold text-slate-950 transition hover:bg-cyan-200">
          Save option
        </button>
      </div>
    </div>
  );
}

function ContextStrip({ decision }: { decision: Decision }) {
  return (
    <div className="grid gap-3 rounded-2xl border border-cyan-300/15 bg-cyan-300/8 p-4 sm:grid-cols-3">
      <MiniStat label="History" value={decision.context_snapshot.history_thin ? "Thin" : "Enough"} />
      <MiniStat label="Wellbeing" value={decision.context_snapshot.wellbeing?.status || "Unknown"} />
      <MiniStat label="Choice" value={decision.selected_option ? `Option ${decision.selected_option}` : "Open"} />
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs font-semibold tracking-[0.14em] text-cyan-100 uppercase">{label}</p>
      <p className="mt-1 font-semibold capitalize text-white">{value}</p>
    </div>
  );
}

function OptionResult({
  option,
  label,
  tracks,
  selected,
  choosing,
  onChoose,
}: {
  option: "A" | "B";
  label: string;
  tracks: Trajectory[];
  selected: "A" | "B" | null;
  choosing: "A" | "B" | null;
  onChoose: (option: "A" | "B") => void;
}) {
  return (
    <article className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold tracking-[0.14em] text-cyan-100 uppercase">Option {option}</p>
          <h3 className="mt-1 text-xl font-semibold text-white">{label}</h3>
        </div>
        {selected === option && <CheckCircle2 className="text-cyan-100" size={22} />}
      </div>
      <div className="mt-4 grid gap-3">
        {tracks.map((track) => (
          <TrackCard key={track.id} track={track} />
        ))}
      </div>
      <button onClick={() => onChoose(option)} disabled={Boolean(choosing)} className="mt-4 inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/[0.06] text-sm font-semibold text-white transition hover:bg-white/[0.1] disabled:opacity-60">
        {choosing === option ? <Loader2 className="animate-spin" size={16} /> : <Save size={16} />}
        Record choice
      </button>
    </article>
  );
}

function TrackCard({ track }: { track: Trajectory }) {
  const weekTwo = track.weeks[1] || track.weeks[0];
  return (
    <div className="rounded-xl border border-white/10 bg-slate-950/55 p-3">
      <div className="flex items-center justify-between gap-3">
        <p className="font-semibold capitalize text-white">{track.track}</p>
        <span className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-2.5 py-1 text-xs font-semibold text-cyan-100">{track.confidence_score}%</span>
      </div>
      <p className="mt-2 text-sm leading-6 text-slate-300">{track.insight}</p>
      {weekTwo && (
        <div className="mt-3 grid grid-cols-4 gap-2 text-center text-xs">
          <Metric label="Sleep" value={`${weekTwo.sleep}h`} />
          <Metric label="Energy" value={String(weekTwo.energy)} />
          <Metric label="Load" value={String(weekTwo.commitments)} />
          <Metric label="Focus" value={`${weekTwo.deep_work}h`} />
        </div>
      )}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-white/[0.04] px-2 py-2">
      <p className="text-slate-500">{label}</p>
      <p className="mt-1 font-semibold text-white">{value}</p>
    </div>
  );
}

function OutcomeForm({
  draft,
  saving,
  message,
  onSubmit,
  onChange,
}: {
  draft: {
    actual_outcome: string;
    regret_level: string;
    sleep_impact: string;
    stress_impact: string;
    what_happened: string;
    recorded_after_days: string;
  };
  saving: boolean;
  message: string | null;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onChange: (value: Partial<typeof draft>) => void;
}) {
  return (
    <form onSubmit={onSubmit} className="mt-4 grid gap-4 border-t border-white/10 pt-4">
      <Field label="Actual outcome" placeholder="What was the result?" value={draft.actual_outcome} onChange={(value) => onChange({ actual_outcome: value })} />
      <TextField label="What happened?" placeholder="Briefly describe sleep, stress, workload, and focus impact." value={draft.what_happened} onChange={(value) => onChange({ what_happened: value })} />
      <div className="grid gap-3 sm:grid-cols-4">
        <NumberField label="Regret" placeholder="1-10" value={draft.regret_level} min={1} max={10} onChange={(value) => onChange({ regret_level: value })} />
        <NumberField label="Sleep" placeholder="1-10" value={draft.sleep_impact} min={1} max={10} onChange={(value) => onChange({ sleep_impact: value })} />
        <NumberField label="Stress" placeholder="1-10" value={draft.stress_impact} min={1} max={10} onChange={(value) => onChange({ stress_impact: value })} />
        <NumberField label="Days" placeholder="14" value={draft.recorded_after_days} min={0} max={365} onChange={(value) => onChange({ recorded_after_days: value })} />
      </div>
      {message && <p className="rounded-xl border border-cyan-300/20 bg-cyan-300/10 px-4 py-3 text-sm text-cyan-100">{message}</p>}
      <button disabled={saving} className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/[0.06] px-4 text-sm font-semibold text-white transition hover:bg-white/[0.1] disabled:opacity-60">
        {saving ? <Loader2 className="animate-spin" size={16} /> : <CheckCircle2 size={16} />}
        Save outcome
      </button>
    </form>
  );
}

function NumberField({ label, placeholder, value, min, max, onChange }: { label: string; placeholder: string; value: string; min: number; max: number; onChange: (value: string) => void }) {
  return (
    <label className="grid gap-2 text-sm font-medium text-slate-300">
      {label}
      <input required type="number" min={min} max={max} value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} className="h-11 rounded-xl border border-white/10 bg-slate-950/80 px-3 text-white outline-none placeholder:text-slate-600 focus:border-cyan-300/50" />
    </label>
  );
}

function groupTrajectories(items: Trajectory[]) {
  return {
    A: items.filter((item) => item.option_key === "A"),
    B: items.filter((item) => item.option_key === "B"),
  };
}
