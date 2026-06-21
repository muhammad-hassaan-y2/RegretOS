"use client";

import {
  Activity,
  ArrowRight,
  BrainCircuit,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  Eye,
  Gauge,
  GitBranch,
  Layers3,
  LineChart,
  LockKeyhole,
  Moon,
  Radar,
  ShieldCheck,
  Sparkles,
  Target,
  TimerReset,
  Zap,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { motion, type Variants } from "framer-motion";
import { HeroScene } from "./hero-scene";

const fadeUp: Variants = {
  hidden: { opacity: 0, y: 22 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.7, ease: [0.22, 1, 0.36, 1] },
  },
};

const stagger: Variants = {
  hidden: {},
  show: {
    transition: {
      staggerChildren: 0.09,
    },
  },
};

const problemCards = [
  {
    title: "One more club",
    text: "A small weekly yes quietly becomes meetings, messages, and context switching.",
    metric: "+4 hrs/week",
    icon: ClipboardList,
  },
  {
    title: "One more project",
    text: "The first sprint feels exciting. Week three is where sleep and focus start paying.",
    metric: "Focus drop",
    icon: Layers3,
  },
  {
    title: "One more deadline",
    text: "Deadlines rarely stay isolated. They collide with labs, exams, jobs, and recovery.",
    metric: "Conflict risk",
    icon: CalendarDays,
  },
];

const features = [
  {
    title: "Future Impact Score",
    text: "A fast pressure signal for workload, reversibility, sleep risk, and deadline load.",
    icon: Gauge,
  },
  {
    title: "Commitment Load Map",
    text: "See how today's yes changes next week's available focus and recovery capacity.",
    icon: Radar,
  },
  {
    title: "Regret Forecast",
    text: "Preview likely regret points before the decision compounds into stress.",
    icon: LineChart,
  },
  {
    title: "AI Reflection Coach",
    text: "Get grounded prompts that help you define boundaries instead of overcommitting.",
    icon: BrainCircuit,
  },
  {
    title: "Weekly Recovery Plan",
    text: "Turn the simulation into a practical recovery guardrail for the next four weeks.",
    icon: TimerReset,
  },
  {
    title: "Audit Log / Explainability",
    text: "Know why the system flagged a risk, what evidence it used, and what it avoided.",
    icon: ShieldCheck,
  },
];

const flow = [
  { label: "Decision", icon: Target },
  { label: "Timeline", icon: GitBranch },
  { label: "Stress Impact", icon: Activity },
  { label: "Better Choice", icon: CheckCircle2 },
];

export function LandingPage() {
  return (
    <main className="relative min-h-screen overflow-hidden bg-[#030712] text-white">
      <div className="landing-grid-bg pointer-events-none fixed inset-0 opacity-55" />
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_18%_10%,rgba(34,211,238,0.22),transparent_32%),radial-gradient(circle_at_80%_4%,rgba(139,92,246,0.18),transparent_30%),linear-gradient(180deg,rgba(3,7,18,0)_0%,#030712_74%)]" />

      <SiteNav />
      <HeroSection />
      <ProblemSection />
      <CoreConceptSection />
      <FeatureSection />
      <DemoPreviewSection />
      <WhyItMattersSection />
      <FinalCtaSection />
    </main>
  );
}

function SiteNav() {
  return (
    <header className="relative z-30 mx-auto flex w-full max-w-7xl items-center justify-between px-5 py-5 sm:px-8">
      <a className="flex items-center gap-3" href="#top" aria-label="Regret OS home">
        <img src="/regret-os-logo.svg" alt="Regret OS" className="h-10 w-10 rounded-xl shadow-[0_0_34px_rgba(34,211,238,0.22)]" />
        <span>
          <span className="block text-sm font-semibold tracking-[0.24em] text-cyan-100 uppercase">
            Regret OS
          </span>
          <span className="hidden text-xs text-slate-400 sm:block">Personal futures analyst</span>
        </span>
      </a>

      <nav className="hidden items-center gap-7 text-sm text-slate-300 md:flex">
        <a className="transition hover:text-white" href="#problem">Problem</a>
        <a className="transition hover:text-white" href="#concept">Concept</a>
        <a className="transition hover:text-white" href="#features">Features</a>
        <a className="transition hover:text-white" href="#demo">Demo</a>
      </nav>

      <a
        href="/auth/sign-up"
        className="rounded-full border border-white/12 bg-white/8 px-3 py-2 text-sm font-semibold text-white backdrop-blur transition hover:border-cyan-300/50 hover:bg-cyan-300/10 sm:px-4"
      >
        <span className="sm:hidden">Join</span>
        <span className="hidden sm:inline">Join us</span>
      </a>
    </header>
  );
}

function HeroSection() {
  return (
    <section id="top" className="relative z-10 mx-auto grid min-h-[calc(100vh-84px)] w-full max-w-7xl items-center gap-12 px-5 pb-20 pt-8 sm:px-8 lg:grid-cols-[1.02fr_0.98fr]">
      <motion.div
        variants={stagger}
        initial={false}
        animate="show"
        className="relative z-10 w-full max-w-[350px] sm:max-w-3xl"
      >
        <motion.div variants={fadeUp} className="mb-6 inline-flex items-center gap-2 rounded-full border border-cyan-300/20 bg-cyan-300/10 px-3 py-2 text-sm font-medium text-cyan-100">
          <Sparkles size={16} />
          Your Personal Futures Analyst
        </motion.div>

        <motion.h1 variants={fadeUp} className="max-w-full text-balance text-4xl font-semibold tracking-[-0.03em] text-white sm:text-6xl lg:text-7xl">
          See the cost of your choices before they compound.
        </motion.h1>

        <motion.p variants={fadeUp} className="mt-6 max-w-2xl text-base leading-8 text-slate-300 sm:text-xl">
          Regret OS helps students understand how today's commitments affect future workload,
          sleep, stress, and focus.
        </motion.p>

        <motion.div variants={fadeUp} className="mt-9 flex w-full max-w-[350px] flex-col gap-3 sm:max-w-full sm:flex-row">
          <a href="/auth/sign-up" className="group inline-flex w-full items-center justify-center gap-2 rounded-full bg-cyan-300 px-6 py-3 font-semibold text-slate-950 shadow-[0_0_44px_rgba(34,211,238,0.32)] transition hover:bg-cyan-200 sm:w-auto">
            Join us
            <ArrowRight size={18} className="transition group-hover:translate-x-1" />
          </a>
          <a href="/auth/sign-in" className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-white/12 bg-white/8 px-6 py-3 font-semibold text-white backdrop-blur transition hover:border-violet-300/50 hover:bg-white/12 sm:w-auto">
            Login
            <Eye size={18} />
          </a>
        </motion.div>

        <motion.div variants={fadeUp} className="mt-10 grid w-full max-w-[350px] grid-cols-1 gap-3 sm:max-w-2xl sm:grid-cols-3">
          <HeroMetric label="Forecast window" value="4 weeks" />
          <HeroMetric label="Decision modes" value="3 paths" />
          <HeroMetric label="Control" value="Human-led" />
        </motion.div>
      </motion.div>

      <motion.div
        initial={false}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
        className="relative min-h-[520px] sm:min-h-[560px] lg:min-h-[680px]"
      >
        <HeroScene />
        <MockPreviewCard />
      </motion.div>
    </section>
  );
}

function HeroMetric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.055] p-4 backdrop-blur">
      <strong className="block text-lg text-white">{value}</strong>
      <span className="mt-1 block text-xs text-slate-400">{label}</span>
    </div>
  );
}

function MockPreviewCard() {
  return (
    <div className="glass-panel cyan-glow absolute left-1/2 top-8 w-[350px] -translate-x-1/2 rounded-3xl p-4 sm:bottom-0 sm:top-auto sm:w-[min(94vw,560px)] sm:p-5 lg:bottom-16">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold tracking-[0.2em] text-cyan-200 uppercase">Decision simulation</p>
          <h2 className="mt-1 text-xl font-semibold text-white">Live workflow forecast</h2>
        </div>
        <span className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-3 py-1 text-xs font-semibold text-cyan-100">
          Secure memory
        </span>
      </div>

      <div className="rounded-2xl border border-white/10 bg-slate-950/60 p-4">
        <div className="flex items-start gap-3">
          <span className="mt-1 grid h-9 w-9 place-items-center rounded-xl bg-violet-400/15 text-violet-200">
            <Zap size={18} />
          </span>
          <div>
            <p className="text-sm text-slate-400">Workflow input</p>
            <p className="mt-1 font-medium text-slate-100">Enter a real commitment to generate a personalized forecast.</p>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3">
          <RiskPill label="Sleep risk" value="Calculated" tone="danger" />
          <RiskPill label="Deadline conflict" value="Calculated" tone="warn" />
          <RiskPill label="Stress window" value="Calculated" tone="cyan" />
          <RiskPill label="Focus reserve" value="Calculated" tone="violet" />
        </div>

        <div className="mt-5 rounded-2xl border border-cyan-300/15 bg-cyan-300/8 p-4">
          <p className="text-xs font-semibold tracking-[0.18em] text-cyan-100 uppercase">Recommendation</p>
          <p className="mt-2 text-sm leading-6 text-slate-100">
            Recommendations appear only after your workflow is saved and scored by the backend.
          </p>
        </div>
      </div>
    </div>
  );
}

function RiskPill({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "danger" | "warn" | "cyan" | "violet";
}) {
  const toneClass = {
    danger: "border-rose-300/20 bg-rose-400/10 text-rose-100",
    warn: "border-amber-300/20 bg-amber-300/10 text-amber-100",
    cyan: "border-cyan-300/20 bg-cyan-300/10 text-cyan-100",
    violet: "border-violet-300/20 bg-violet-300/10 text-violet-100",
  }[tone];

  return (
    <div className={`rounded-2xl border p-3 ${toneClass}`}>
      <span className="block text-xs text-slate-400">{label}</span>
      <strong className="mt-1 block text-sm">{value}</strong>
    </div>
  );
}

function ProblemSection() {
  return (
    <section id="problem" className="relative z-10 mx-auto w-full max-w-7xl px-5 py-24 sm:px-8">
      <SectionHeader
        eyebrow="The hidden cost"
        title="Students make decisions in isolation. Consequences compound in systems."
        text="A yes feels small today because the calendar still looks survivable. Regret OS visualizes the delayed cost: stress, missed deadlines, reduced sleep, and scattered focus."
      />

      <motion.div variants={stagger} initial="hidden" whileInView="show" viewport={{ once: true, amount: 0.2 }} className="mt-12 grid gap-5 md:grid-cols-3">
        {problemCards.map((card) => (
          <ProblemCard key={card.title} {...card} />
        ))}
      </motion.div>
    </section>
  );
}

function ProblemCard({
  title,
  text,
  metric,
  icon: Icon,
}: {
  title: string;
  text: string;
  metric: string;
  icon: LucideIcon;
}) {
  return (
    <motion.article variants={fadeUp} className="glass-panel rounded-3xl p-6">
      <div className="flex items-start justify-between gap-4">
        <span className="grid h-12 w-12 place-items-center rounded-2xl bg-white/8 text-cyan-100">
          <Icon size={22} />
        </span>
        <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-semibold text-slate-300">
          {metric}
        </span>
      </div>
      <h3 className="mt-7 text-2xl font-semibold text-white">{title}</h3>
      <p className="mt-3 leading-7 text-slate-400">{text}</p>
      <div className="mt-7 h-2 overflow-hidden rounded-full bg-white/8">
        <div className="h-full w-2/3 rounded-full bg-gradient-to-r from-cyan-300 to-violet-400" />
      </div>
    </motion.article>
  );
}

function CoreConceptSection() {
  return (
    <section id="concept" className="relative z-10 mx-auto w-full max-w-7xl px-5 py-24 sm:px-8">
      <div className="glass-panel overflow-hidden rounded-[2rem] p-6 sm:p-10">
        <div className="grid gap-10 lg:grid-cols-[0.9fr_1.1fr] lg:items-center">
          <SectionHeader
            eyebrow="Core concept"
            title="Your future workload, simulated."
            text="Regret OS turns a choice into a projected four-week impact map. It does not make the decision for you; it shows what the decision may cost."
            align="left"
          />

          <div className="grid gap-4 sm:grid-cols-4">
            {flow.map((item, index) => (
              <FlowStep key={item.label} index={index + 1} {...item} />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

function FlowStep({
  label,
  icon: Icon,
  index,
}: {
  label: string;
  icon: LucideIcon;
  index: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.4 }}
      transition={{ delay: index * 0.06, duration: 0.5 }}
      className="relative rounded-3xl border border-white/10 bg-white/[0.055] p-5"
    >
      <span className="mb-8 inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-cyan-300/10 text-cyan-100">
        <Icon size={21} />
      </span>
      <span className="absolute right-5 top-5 text-xs font-semibold text-slate-500">0{index}</span>
      <h3 className="text-lg font-semibold text-white">{label}</h3>
      {index < flow.length && (
        <ArrowRight className="absolute -right-4 top-1/2 hidden -translate-y-1/2 text-cyan-200/60 sm:block" size={24} />
      )}
    </motion.div>
  );
}

function FeatureSection() {
  return (
    <section id="features" className="relative z-10 mx-auto w-full max-w-7xl px-5 py-24 sm:px-8">
      <SectionHeader
        eyebrow="Product system"
        title="A productivity OS for decisions, not another task list."
        text="Regret OS combines forecasts, explainable signals, and recovery planning so students can choose with more context."
      />

      <motion.div variants={stagger} initial="hidden" whileInView="show" viewport={{ once: true, amount: 0.15 }} className="mt-12 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {features.map((feature) => (
          <FeatureCard key={feature.title} {...feature} />
        ))}
      </motion.div>
    </section>
  );
}

function FeatureCard({
  title,
  text,
  icon: Icon,
}: {
  title: string;
  text: string;
  icon: LucideIcon;
}) {
  return (
    <motion.article variants={fadeUp} className="group rounded-3xl border border-white/10 bg-white/[0.045] p-6 transition hover:border-cyan-300/30 hover:bg-white/[0.07]">
      <span className="grid h-12 w-12 place-items-center rounded-2xl bg-slate-900 text-cyan-100 ring-1 ring-white/10 transition group-hover:bg-cyan-300/10">
        <Icon size={22} />
      </span>
      <h3 className="mt-7 text-xl font-semibold text-white">{title}</h3>
      <p className="mt-3 leading-7 text-slate-400">{text}</p>
    </motion.article>
  );
}

function DemoPreviewSection() {
  return (
    <section id="demo" className="relative z-10 mx-auto w-full max-w-7xl px-5 py-24 sm:px-8">
      <SectionHeader
        eyebrow="Demo preview"
        title="A product screenshot built for the moment before overcommitment."
        text="The interface frames one real question, then shows delayed risk with enough explanation to support a better choice."
      />

      <div className="glass-panel violet-glow mx-auto mt-12 max-w-5xl overflow-hidden rounded-[2rem]">
        <div className="flex flex-col gap-4 border-b border-white/10 bg-white/[0.04] p-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-violet-300/15 text-violet-100">
              <Moon size={19} />
            </span>
            <div>
              <p className="text-sm font-semibold text-white">Decision simulation</p>
              <p className="text-xs text-slate-400">Forecast generated from workload, sleep, and deadline signals</p>
            </div>
          </div>
          <span className="rounded-full border border-cyan-300/20 bg-cyan-300/10 px-3 py-1 text-xs font-semibold text-cyan-100">
            Explainable output
          </span>
        </div>

        <div className="grid gap-0 lg:grid-cols-[0.86fr_1.14fr]">
          <div className="border-b border-white/10 p-6 lg:border-b-0 lg:border-r">
            <label className="text-xs font-semibold tracking-[0.2em] text-slate-500 uppercase">Input</label>
            <div className="mt-3 rounded-3xl border border-white/10 bg-slate-950/80 p-5">
              <p className="text-lg font-semibold text-white">Saved workflow from your dashboard</p>
              <p className="mt-3 text-sm leading-6 text-slate-400">
                Workload, sleep, stress, focus, deadline, and confidence are read from the workflow API.
              </p>
            </div>
            <div className="mt-5 grid grid-cols-2 gap-3">
              <MiniStat label="Current load" value="Dynamic" />
              <MiniStat label="Extra time" value="Dynamic" />
              <MiniStat label="Focus state" value="Dynamic" />
              <MiniStat label="Deadline pressure" value="Dynamic" />
            </div>
          </div>

          <div className="p-6">
            <div className="grid gap-3 sm:grid-cols-3">
              <OutputCard label="Sleep risk" value="Calculated" tone="danger" />
              <OutputCard label="Deadline conflict" value="Calculated" tone="warn" />
              <OutputCard label="Stress window" value="Calculated" tone="cyan" />
            </div>

            <div className="mt-5 rounded-3xl border border-white/10 bg-white/[0.045] p-5">
              <div className="mb-4 flex items-center justify-between">
                <p className="font-semibold text-white">Four-week impact</p>
                <p className="text-xs text-slate-500">sleep / load / focus</p>
              </div>
              <TimelinePreview />
            </div>

            <div className="mt-5 rounded-3xl border border-cyan-300/15 bg-cyan-300/8 p-5">
              <p className="text-xs font-semibold tracking-[0.2em] text-cyan-100 uppercase">Recommendation</p>
              <p className="mt-3 text-lg font-semibold text-white">
                Generated from your saved workflow.
              </p>
              <p className="mt-2 text-sm leading-6 text-slate-300">
                Regret OS stores the workflow in Postgres and recalculates when inputs change.
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <span className="block text-xs text-slate-500">{label}</span>
      <strong className="mt-1 block text-sm text-white">{value}</strong>
    </div>
  );
}

function OutputCard({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "danger" | "warn" | "cyan";
}) {
  const toneClass = {
    danger: "from-rose-400/24 to-rose-400/6 text-rose-100",
    warn: "from-amber-300/24 to-amber-300/6 text-amber-100",
    cyan: "from-cyan-300/24 to-cyan-300/6 text-cyan-100",
  }[tone];

  return (
    <div className={`rounded-3xl border border-white/10 bg-gradient-to-br ${toneClass} p-4`}>
      <span className="block text-xs text-slate-400">{label}</span>
      <strong className="mt-2 block text-xl">{value}</strong>
    </div>
  );
}

function TimelinePreview() {
  const weeks = [
    { week: "W1", sleep: "72%", load: "62%", focus: "78%" },
    { week: "W2", sleep: "61%", load: "74%", focus: "64%" },
    { week: "W3", sleep: "46%", load: "91%", focus: "42%" },
    { week: "W4", sleep: "52%", load: "84%", focus: "51%" },
  ];

  return (
    <div className="grid gap-4">
      {weeks.map((item) => (
        <div key={item.week} className="grid grid-cols-[34px_1fr] items-center gap-3">
          <span className="text-xs font-semibold text-slate-500">{item.week}</span>
          <div className="grid gap-2">
            <TimelineBar color="bg-cyan-300" width={item.sleep} />
            <TimelineBar color="bg-rose-400" width={item.load} />
            <TimelineBar color="bg-violet-400" width={item.focus} />
          </div>
        </div>
      ))}
    </div>
  );
}

function TimelineBar({ color, width }: { color: string; width: string }) {
  return (
    <div className="h-2 overflow-hidden rounded-full bg-white/8">
      <div className={`h-full rounded-full ${color}`} style={{ width }} />
    </div>
  );
}

function WhyItMattersSection() {
  return (
    <section className="relative z-10 mx-auto w-full max-w-7xl px-5 py-24 sm:px-8">
      <div className="grid gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="glass-panel rounded-[2rem] p-8">
          <LockKeyhole className="text-cyan-100" size={30} />
          <h2 className="mt-8 text-balance text-3xl font-semibold tracking-[-0.02em] text-white sm:text-4xl">
            More than a to-do list.
          </h2>
          <p className="mt-5 leading-8 text-slate-300">
            Task apps help after you commit. Regret OS helps before commitment, when the best
            decision is still available.
          </p>
        </div>
        <div className="grid gap-5 sm:grid-cols-2">
          <MatterCard
            title="Decision support for student life"
            text="Designed around classes, clubs, jobs, hackathons, exams, and uneven recovery time."
            icon={Target}
          />
          <MatterCard
            title="Responsible AI by design"
            text="Recommendations stay explainable, uncertainty stays visible, and the final choice stays human."
            icon={ShieldCheck}
          />
        </div>
      </div>
    </section>
  );
}

function MatterCard({
  title,
  text,
  icon: Icon,
}: {
  title: string;
  text: string;
  icon: LucideIcon;
}) {
  return (
    <div className="rounded-[2rem] border border-white/10 bg-white/[0.045] p-7">
      <span className="grid h-12 w-12 place-items-center rounded-2xl bg-cyan-300/10 text-cyan-100">
        <Icon size={22} />
      </span>
      <h3 className="mt-7 text-xl font-semibold text-white">{title}</h3>
      <p className="mt-3 leading-7 text-slate-400">{text}</p>
    </div>
  );
}

function FinalCtaSection() {
  return (
    <section id="waitlist" className="relative z-10 mx-auto w-full max-w-7xl px-5 py-24 sm:px-8">
      <div className="cyan-glow overflow-hidden rounded-[2.2rem] border border-cyan-300/20 bg-[radial-gradient(circle_at_50%_0%,rgba(34,211,238,0.22),transparent_42%),linear-gradient(135deg,rgba(15,23,42,0.92),rgba(2,6,23,0.94))] p-8 text-center sm:p-14">
        <p className="text-sm font-semibold tracking-[0.22em] text-cyan-100 uppercase">Regret OS</p>
        <h2 className="mx-auto mt-5 max-w-4xl text-balance text-4xl font-semibold tracking-[-0.03em] text-white sm:text-6xl">
          Make better choices before they become regret.
        </h2>
        <p className="mx-auto mt-5 max-w-2xl leading-8 text-slate-300">
          Start with a single decision. See the future cost. Choose with context.
        </p>
        <a href="/auth/sign-up" className="mt-9 inline-flex items-center justify-center gap-2 rounded-full bg-cyan-300 px-7 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200">
          Join us
          <ArrowRight size={18} />
        </a>
      </div>
    </section>
  );
}

function SectionHeader({
  eyebrow,
  title,
  text,
  align = "center",
}: {
  eyebrow: string;
  title: string;
  text: string;
  align?: "left" | "center";
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.3 }}
      transition={{ duration: 0.65 }}
      className={align === "center" ? "mx-auto max-w-3xl text-center" : "max-w-2xl"}
    >
      <p className="text-sm font-semibold tracking-[0.22em] text-cyan-100 uppercase">{eyebrow}</p>
      <h2 className="mt-4 text-balance text-3xl font-semibold tracking-[-0.025em] text-white sm:text-5xl">
        {title}
      </h2>
      <p className="mt-5 text-lg leading-8 text-slate-400">{text}</p>
    </motion.div>
  );
}
