import Link from "next/link";
import { ArrowLeft, ShieldCheck } from "lucide-react";

export default function PrivacyPage() {
  return (
    <main className="min-h-screen bg-[#030712] px-5 py-10 text-white">
      <div className="landing-grid-bg pointer-events-none fixed inset-0 opacity-40" />
      <section className="relative z-10 mx-auto max-w-3xl">
        <Link href="/" className="inline-flex items-center gap-2 text-sm font-semibold text-slate-300 hover:text-cyan-100">
          <ArrowLeft size={16} />
          Back
        </Link>
        <div className="glass-panel mt-8 rounded-[2rem] p-7">
          <ShieldCheck className="text-cyan-100" size={34} />
          <h1 className="mt-6 text-4xl font-semibold tracking-[-0.03em]">Privacy and responsible AI</h1>
          <div className="mt-6 grid gap-5 leading-7 text-slate-300">
            <p>
              Regret OS stores account data, baseline calibration, daily check-ins, decision simulations,
              trajectories, human choices, outcomes, and audit logs so forecasts can be explained and reviewed.
            </p>
            <p>
              The AI does not make decisions for students. It surfaces possible futures, confidence, evidence,
              and uncertainty. The student remains responsible for recording the actual choice.
            </p>
            <p>
              Users can export their data or delete their account from the backend privacy endpoints:
              <span className="font-semibold text-cyan-100"> /privacy/export</span> and
              <span className="font-semibold text-cyan-100"> /privacy/account</span>.
            </p>
            <p>
              Production deployments should configure HTTPS, secure cookies, SMTP, rate limits, and database
              migrations before collecting real student data.
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
