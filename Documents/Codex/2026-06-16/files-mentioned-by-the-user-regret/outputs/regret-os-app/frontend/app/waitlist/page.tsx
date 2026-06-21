"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { ArrowLeft, ArrowRight, BrainCircuit, CheckCircle2, Loader2 } from "lucide-react";
import { apiRequest } from "@/lib/api";

export default function WaitlistPage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    const formData = new FormData(event.currentTarget);

    try {
      await apiRequest("/waitlist", {
        method: "POST",
        body: {
          name: String(formData.get("name") || ""),
          email: String(formData.get("email") || ""),
          school: String(formData.get("school") || ""),
          biggest_productivity_struggle: String(formData.get("struggle") || ""),
        },
      });
      setSubmitted(true);
      event.currentTarget.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not join the waitlist.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#030712] text-white">
      <div className="landing-grid-bg pointer-events-none fixed inset-0 opacity-45" />
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_20%_10%,rgba(34,211,238,0.18),transparent_32%),radial-gradient(circle_at_76%_0%,rgba(139,92,246,0.14),transparent_30%)]" />
      <section className="relative z-10 mx-auto grid min-h-screen w-full max-w-6xl items-center gap-10 px-5 py-12 lg:grid-cols-[0.9fr_1.1fr]">
        <div>
          <Link href="/" className="inline-flex items-center gap-2 text-sm font-semibold text-cyan-100">
            <ArrowLeft size={17} />
            Back to landing
          </Link>
          <div className="mt-10 inline-flex items-center gap-3 rounded-full border border-cyan-300/20 bg-cyan-300/10 px-4 py-2 text-cyan-100">
            <BrainCircuit size={18} />
            Waitlist signal
          </div>
          <h1 className="mt-6 max-w-xl text-4xl font-semibold tracking-[-0.03em] sm:text-6xl">
            Join the student decision-support waitlist.
          </h1>
          <p className="mt-5 max-w-lg text-lg leading-8 text-slate-300">
            Help shape Regret OS around real student overload: deadlines, clubs, jobs, hackathons, sleep, and recovery.
          </p>
        </div>

        <div className="glass-panel cyan-glow mx-auto w-full max-w-lg rounded-[2rem] p-6 sm:p-8">
          {submitted ? (
            <div className="py-8 text-center">
              <CheckCircle2 className="mx-auto text-cyan-200" size={46} />
              <h2 className="mt-6 text-2xl font-semibold">You are on the waitlist.</h2>
              <p className="mt-3 leading-7 text-slate-300">
                Your signal is saved. The next product step is the dashboard and simulator flow.
              </p>
              <Link href="/auth/sign-up" className="mt-8 inline-flex items-center justify-center gap-2 rounded-full bg-cyan-300 px-6 py-3 font-semibold text-slate-950">
                Join us
                <ArrowRight size={18} />
              </Link>
            </div>
          ) : (
            <>
              <h2 className="text-2xl font-semibold">Reserve access</h2>
              <p className="mt-2 text-sm text-slate-400">Your request is saved securely for early access.</p>
              <form onSubmit={onSubmit} className="mt-8 grid gap-4">
                <label className="grid gap-2 text-sm font-medium text-slate-300">
                  Name
                  <input name="name" required minLength={2} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50" />
                </label>
                <label className="grid gap-2 text-sm font-medium text-slate-300">
                  Email
                  <input name="email" required type="email" className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50" />
                </label>
                <label className="grid gap-2 text-sm font-medium text-slate-300">
                  School / university
                  <input name="school" required minLength={2} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50" />
                </label>
                <label className="grid gap-2 text-sm font-medium text-slate-300">
                  Biggest productivity struggle
                  <textarea name="struggle" required minLength={10} rows={4} className="resize-none rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50" />
                </label>
                {error && <p className="rounded-2xl border border-rose-300/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">{error}</p>}
                <button disabled={loading} className="inline-flex items-center justify-center gap-2 rounded-full bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-60">
                  {loading ? <Loader2 className="animate-spin" size={18} /> : <ArrowRight size={18} />}
                  Join us
                </button>
              </form>
            </>
          )}
        </div>
      </section>
    </main>
  );
}
