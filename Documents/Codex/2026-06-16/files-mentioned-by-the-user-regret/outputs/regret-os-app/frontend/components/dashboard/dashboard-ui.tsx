import { AlertTriangle, CheckCircle2, CircleGauge, Moon, Sparkles } from "lucide-react";
import type { RiskLevel } from "@/lib/api";

export function RiskBadge({ level }: { level: RiskLevel }) {
  const classes = {
    low: "border-emerald-300/20 bg-emerald-400/10 text-emerald-100",
    medium: "border-amber-300/20 bg-amber-300/10 text-amber-100",
    high: "border-rose-300/20 bg-rose-400/10 text-rose-100",
  }[level];

  return (
    <span className={`inline-flex rounded-full border px-3 py-1 text-xs font-semibold capitalize ${classes}`}>
      {level}
    </span>
  );
}

export function ScoreRing({ score }: { score: number }) {
  const color = score >= 75 ? "text-rose-200" : score >= 50 ? "text-amber-100" : "text-cyan-100";

  return (
    <div className="relative grid h-28 w-28 place-items-center rounded-full border border-white/10 bg-white/[0.05]">
      <div className="absolute inset-2 rounded-full border border-cyan-300/20" />
      <strong className={`text-3xl ${color}`}>{score}</strong>
      <span className="absolute bottom-7 text-[10px] font-semibold tracking-[0.18em] text-slate-500 uppercase">impact</span>
    </div>
  );
}

export function StatCard({
  label,
  value,
  helper,
  icon,
}: {
  label: string;
  value: string;
  helper: string;
  icon?: "score" | "sleep" | "stress" | "count";
}) {
  const Icon = icon === "sleep" ? Moon : icon === "stress" ? AlertTriangle : icon === "count" ? Sparkles : CircleGauge;

  return (
    <article className="rounded-3xl border border-white/10 bg-white/[0.045] p-5">
      <div className="flex items-center justify-between gap-4">
        <span className="grid h-11 w-11 place-items-center rounded-2xl bg-cyan-300/10 text-cyan-100">
          <Icon size={21} />
        </span>
      </div>
      <p className="mt-6 text-sm text-slate-400">{label}</p>
      <strong className="mt-2 block text-2xl text-white">{value}</strong>
      <p className="mt-2 text-sm leading-6 text-slate-500">{helper}</p>
    </article>
  );
}

export function EmptyState({ title, text }: { title: string; text: string }) {
  return (
    <div className="rounded-3xl border border-dashed border-white/15 bg-white/[0.035] p-8 text-center">
      <CheckCircle2 className="mx-auto text-cyan-200" size={34} />
      <h3 className="mt-5 text-xl font-semibold text-white">{title}</h3>
      <p className="mx-auto mt-3 max-w-md leading-7 text-slate-400">{text}</p>
    </div>
  );
}
