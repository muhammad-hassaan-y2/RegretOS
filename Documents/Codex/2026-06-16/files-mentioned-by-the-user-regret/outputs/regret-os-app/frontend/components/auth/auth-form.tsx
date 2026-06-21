"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { ArrowRight, Loader2 } from "lucide-react";

type Mode = "sign-in" | "sign-up";

export function AuthForm({ mode }: { mode: Mode }) {
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const isSignup = mode === "sign-up";

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    const url = new URL(window.location.href);
    if (mode === "sign-up" && url.searchParams.get("reason") === "session") {
      setNotice("Create an account to use the simulator and save records.");
    }
    if (url.searchParams.has("password") || url.searchParams.has("email") || url.searchParams.has("reason")) {
      window.history.replaceState(null, "", url.pathname);
    }
  }, [mode]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const response = await fetch(isSignup ? "/api/auth/sign-up" : "/api/auth/sign-in", {
        method: "POST",
        headers: { "X-Regret-Auth-Client": "1" },
        body: new FormData(event.currentTarget),
        cache: "no-store",
        credentials: "include",
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => null);
        throw new Error(payload?.detail || (isSignup ? "Could not create account." : "Invalid email or password."));
      }
      window.location.assign("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#030712] text-white">
      <div className="landing-grid-bg pointer-events-none fixed inset-0 opacity-45" />
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_24%_12%,rgba(34,211,238,0.2),transparent_32%),radial-gradient(circle_at_82%_12%,rgba(139,92,246,0.16),transparent_34%)]" />
      <section className="relative z-10 mx-auto grid min-h-screen w-full max-w-6xl items-center gap-10 px-5 py-12 lg:grid-cols-[0.9fr_1.1fr]">
        <div>
          <Link href="/" className="inline-flex items-center gap-3 text-cyan-100">
            <img src="/regret-os-logo.svg" alt="Regret OS" className="h-11 w-11 rounded-2xl shadow-[0_0_30px_rgba(34,211,238,0.18)]" />
            <span className="text-sm font-semibold tracking-[0.22em] uppercase">Regret OS</span>
          </Link>
          <h1 className="mt-10 max-w-xl text-4xl font-semibold tracking-[-0.03em] sm:text-6xl">
            {isSignup ? "Start forecasting better decisions." : "Welcome back to your futures analyst."}
          </h1>
          <p className="mt-5 max-w-lg text-lg leading-8 text-slate-300">
            {isSignup
              ? "Create your account and test the decision simulator with real workload, sleep, and stress signals."
              : "Sign in to review your history, create a new simulation, and keep your choices explainable."}
          </p>
        </div>

        <div className="glass-panel cyan-glow mx-auto w-full max-w-md rounded-[2rem] p-6 sm:p-8">
          <h2 className="text-2xl font-semibold">{isSignup ? "Create account" : "Sign in"}</h2>
          <p className="mt-2 text-sm text-slate-400">
            {isSignup ? "Use an email and secure password." : "Continue with your Regret OS account."}
          </p>

          <form method="post" action={isSignup ? "/api/auth/sign-up" : "/api/auth/sign-in"} onSubmit={onSubmit} className="mt-8 grid gap-4">
            {isSignup && (
              <label className="grid gap-2 text-sm font-medium text-slate-300">
                Name
                <input name="name" required minLength={2} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-cyan-300/50" />
              </label>
            )}
            <label className="grid gap-2 text-sm font-medium text-slate-300">
              Email
              <input name="email" required type="email" className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-cyan-300/50" />
            </label>
            <label className="grid gap-2 text-sm font-medium text-slate-300">
              Password
              <input name="password" required type="password" minLength={8} className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-cyan-300/50" />
            </label>

            {error && <p className="rounded-2xl border border-rose-300/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-100">{error}</p>}
            {notice && <p className="rounded-2xl border border-cyan-300/20 bg-cyan-300/10 px-4 py-3 text-sm text-cyan-100">{notice}</p>}

            <button disabled={loading} className="mt-2 inline-flex items-center justify-center gap-2 rounded-full bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-60">
              {loading ? <Loader2 className="animate-spin" size={18} /> : <ArrowRight size={18} />}
              {isSignup ? "Create account" : "Sign in"}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            {isSignup ? "Already have an account?" : "New to Regret OS?"}{" "}
            <Link className="font-semibold text-cyan-100 hover:text-cyan-200" href={isSignup ? "/auth/sign-in" : "/auth/sign-up"}>
              {isSignup ? "Sign in" : "Create account"}
            </Link>
          </p>
          {!isSignup && (
            <p className="mt-3 text-center text-sm">
              <Link className="font-semibold text-slate-300 hover:text-cyan-100" href="/auth/forgot-password">
                Reset password
              </Link>
            </p>
          )}
        </div>
      </section>
    </main>
  );
}
