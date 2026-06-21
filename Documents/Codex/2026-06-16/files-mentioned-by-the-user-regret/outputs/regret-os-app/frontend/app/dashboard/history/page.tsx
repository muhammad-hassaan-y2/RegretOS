"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ArrowRight, BarChart3, CalendarDays } from "lucide-react";
import { apiRequest, Decision } from "@/lib/api";
import { EmptyState } from "@/components/dashboard/dashboard-ui";

export default function HistoryPage() {
  const [items, setItems] = useState<Decision[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDate, setSelectedDate] = useState<string>(() => toDateKey(new Date()));

  useEffect(() => {
    apiRequest<Decision[]>("/decisions", { auth: true })
      .then(setItems)
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load decisions."))
      .finally(() => setLoading(false));
  }, []);

  const activity = useMemo(() => buildActivity(items), [items]);
  const selectedItems = useMemo(
    () => items.filter((item) => toDateKey(new Date(item.created_at)) === selectedDate),
    [items, selectedDate],
  );
  const graph = useMemo(() => buildGraph(items), [items]);
  const maxGraphValue = Math.max(1, ...graph.map((item) => item.count));

  return (
    <div className="mx-auto max-w-6xl">
      <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold tracking-[0.22em] text-cyan-100 uppercase">History</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-[-0.02em] text-white sm:text-5xl">Decision memory.</h1>
          <p className="mt-4 max-w-2xl leading-8 text-slate-400">
            Every decision keeps its options, saved trajectories, confidence evidence, and human choice state.
          </p>
        </div>
        <Link href="/dashboard/simulate" className="inline-flex items-center justify-center gap-2 rounded-full bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200">
          New simulation
          <ArrowRight size={18} />
        </Link>
      </div>

      {error && <p className="mt-6 rounded-2xl border border-rose-300/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">{error}</p>}

      <div className="mt-8 grid gap-5 lg:grid-cols-[0.82fr_1.18fr]">
        <section className="glass-panel rounded-[2rem] p-5">
          <div className="flex items-center gap-3">
            <CalendarDays className="text-cyan-100" size={22} />
            <h2 className="text-xl font-semibold text-white">Activity calendar</h2>
          </div>
          <div className="mt-5 grid grid-cols-7 gap-2">
            {activity.map((day) => (
              <button
                key={day.key}
                type="button"
                onClick={() => setSelectedDate(day.key)}
                className={`aspect-square rounded-2xl border p-2 text-left transition ${
                  selectedDate === day.key
                    ? "border-cyan-300/45 bg-cyan-300/15"
                    : day.count > 0
                      ? "border-white/10 bg-white/[0.07] hover:border-cyan-300/25"
                      : "border-white/10 bg-white/[0.025] hover:bg-white/[0.045]"
                }`}
              >
                <span className="block text-xs text-slate-500">{day.weekday}</span>
                <span className="mt-1 block text-sm font-semibold text-white">{day.day}</span>
                {day.count > 0 && <span className="mt-2 block h-1.5 rounded-full bg-cyan-300" />}
              </button>
            ))}
          </div>
          <div className="mt-5 rounded-2xl border border-white/10 bg-white/[0.035] p-4">
            <p className="text-xs font-semibold tracking-[0.16em] text-slate-500 uppercase">Selected date</p>
            <p className="mt-2 font-semibold text-white">{formatDateLabel(selectedDate)}</p>
            <p className="mt-1 text-sm text-slate-400">{selectedItems.length} record(s)</p>
          </div>
        </section>

        <section className="glass-panel rounded-[2rem] p-5">
          <div className="flex items-center gap-3">
            <BarChart3 className="text-cyan-100" size={22} />
            <h2 className="text-xl font-semibold text-white">Decision graph</h2>
          </div>
          <div className="mt-5 flex h-40 items-end gap-2 rounded-2xl border border-white/10 bg-slate-950/45 p-4">
            {graph.map((item) => (
              <div key={item.key} className="flex h-full flex-1 flex-col justify-end gap-2">
                <div className="rounded-t-lg bg-cyan-300/80 transition" style={{ height: `${Math.max(8, (item.count / maxGraphValue) * 100)}%` }} />
                <p className="text-center text-[11px] text-slate-500">{item.label}</p>
              </div>
            ))}
          </div>
          <div className="mt-5 grid gap-3 sm:grid-cols-3">
            <SummaryPill label="Total" value={String(items.length)} />
            <SummaryPill label="Chosen" value={String(items.filter((item) => item.selected_option).length)} />
            <SummaryPill label="Open" value={String(items.filter((item) => !item.selected_option).length)} />
          </div>
        </section>
      </div>

      <section className="glass-panel mt-5 rounded-[2rem] p-5">
        <div className="flex flex-col gap-2 border-b border-white/10 px-1 pb-4 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-white">Records for {formatDateLabel(selectedDate)}</h2>
            <p className="mt-1 text-sm text-slate-400">Decision records, options, choice state, and trajectory count.</p>
          </div>
          {items.length > 0 && (
            <button type="button" onClick={() => setSelectedDate(toDateKey(new Date(items[0].created_at)))} className="w-fit rounded-full border border-white/10 bg-white/[0.05] px-3 py-1.5 text-sm font-semibold text-slate-300 transition hover:bg-white/[0.08]">
              Latest
            </button>
          )}
        </div>
        <div className="grid gap-3 pt-4">
          {selectedItems.map((item) => (
            <article key={item.id} className="grid gap-4 rounded-3xl border border-white/10 bg-white/[0.04] p-4 lg:grid-cols-[1.1fr_0.75fr_0.45fr_0.45fr] lg:items-center">
              <div>
                <h2 className="font-semibold text-white">{item.title}</h2>
                <p className="mt-2 line-clamp-2 text-sm leading-6 text-slate-400">{item.prompt}</p>
              </div>
              <div className="text-sm leading-6 text-slate-300">
                <p>A: {item.option_a_label}</p>
                <p>B: {item.option_b_label}</p>
              </div>
              <span className="w-fit rounded-full border border-white/10 bg-white/[0.06] px-3 py-1 text-sm font-semibold">
                {item.selected_option ? `Option ${item.selected_option}` : "Open"}
              </span>
              <span className="text-sm text-slate-500">{item.trajectories.length} tracks</span>
            </article>
          ))}
          {!loading && items.length === 0 && <EmptyState title="No decisions saved" text="Create a two-option simulation and Regret OS will keep the memory here." />}
          {!loading && items.length > 0 && selectedItems.length === 0 && <EmptyState title="No records on this date" text="Pick a highlighted day in the calendar or create a new simulation." />}
        </div>
      </section>
    </div>
  );
}

function SummaryPill({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <p className="text-xs font-semibold tracking-[0.16em] text-slate-500 uppercase">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-white">{value}</p>
    </div>
  );
}

function buildActivity(items: Decision[]) {
  const counts = new Map<string, number>();
  items.forEach((item) => {
    const key = toDateKey(new Date(item.created_at));
    counts.set(key, (counts.get(key) || 0) + 1);
  });

  return Array.from({ length: 28 }, (_, index) => {
    const date = new Date();
    date.setDate(date.getDate() - (27 - index));
    const key = toDateKey(date);
    return {
      key,
      day: String(date.getDate()),
      weekday: date.toLocaleDateString(undefined, { weekday: "short" }).slice(0, 2),
      count: counts.get(key) || 0,
    };
  });
}

function buildGraph(items: Decision[]) {
  const days = buildActivity(items).slice(-10);
  return days.map((day) => ({
    key: day.key,
    label: String(Number(day.day)),
    count: day.count,
  }));
}

function toDateKey(date: Date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function formatDateLabel(key: string) {
  const [year, month, day] = key.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}
