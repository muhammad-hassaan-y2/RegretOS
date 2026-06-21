"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { ArrowLeft, Loader2, Send } from "lucide-react";
import { apiRequest } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [message, setMessage] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setLoading(true);
    setMessage(null);
    setDevToken(null);
    try {
      const response = await apiRequest<{ ok: boolean; message: string; reset_token?: string | null }>("/auth/password-reset/request", {
        method: "POST",
        body: { email: String(form.get("email") || "") },
      });
      setMessage(response.message);
      setDevToken(response.reset_token || null);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Could not create reset token.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#030712] px-5 py-10 text-white">
      <div className="landing-grid-bg pointer-events-none fixed inset-0 opacity-40" />
      <section className="relative z-10 mx-auto grid min-h-[80vh] max-w-md place-items-center">
        <div className="glass-panel w-full rounded-[2rem] p-7">
          <Link href="/auth/sign-in" className="inline-flex items-center gap-2 text-sm font-semibold text-slate-300 hover:text-cyan-100">
            <ArrowLeft size={16} />
            Back to sign in
          </Link>
          <h1 className="mt-8 text-3xl font-semibold">Reset password</h1>
          <p className="mt-3 leading-7 text-slate-400">Enter your email and Regret OS will create a reset link.</p>
          <form onSubmit={onSubmit} className="mt-6 grid gap-4">
            <label className="grid gap-2 text-sm font-medium text-slate-300">
              Email
              <input name="email" type="email" required className="rounded-2xl border border-white/10 bg-slate-950/80 px-4 py-3 text-white outline-none focus:border-cyan-300/50" />
            </label>
            <button disabled={loading} className="inline-flex items-center justify-center gap-2 rounded-full bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:opacity-60">
              {loading ? <Loader2 className="animate-spin" size={18} /> : <Send size={18} />}
              Send reset link
            </button>
          </form>
          {message && <p className="mt-5 rounded-2xl border border-cyan-300/20 bg-cyan-300/10 px-4 py-3 text-sm text-cyan-100">{message}</p>}
          {devToken && (
            <Link href={`/auth/reset-password?token=${encodeURIComponent(devToken)}`} className="mt-4 inline-flex text-sm font-semibold text-cyan-100 hover:text-cyan-200">
              Continue with development reset token
            </Link>
          )}
        </div>
      </section>
    </main>
  );
}
