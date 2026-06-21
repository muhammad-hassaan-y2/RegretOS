"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { LogOut, ShieldCheck } from "lucide-react";
import { apiRequest, clearAuthSession, User } from "@/lib/api";

export default function SettingsPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    apiRequest<User>("/auth/me", { auth: true }).then(setUser);
  }, []);

  async function signOut() {
    await clearAuthSession();
    router.push("/");
  }

  return (
    <div className="mx-auto max-w-5xl">
      <p className="text-sm font-semibold tracking-[0.22em] text-cyan-100 uppercase">Settings</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-[-0.02em] text-white sm:text-5xl">Account settings.</h1>
      <p className="mt-4 max-w-2xl leading-8 text-slate-400">
        Manage your Regret OS session and account identity.
      </p>

      <div className="mt-8 max-w-xl">
        <section className="glass-panel rounded-[2rem] p-6">
          <ShieldCheck className="text-cyan-100" size={28} />
          <h2 className="mt-6 text-xl font-semibold text-white">Account</h2>
          <div className="mt-5 rounded-3xl border border-white/10 bg-white/[0.04] p-5">
            <p className="text-sm text-slate-500">Name</p>
            <p className="mt-1 font-semibold text-white">{user?.name || "Loading"}</p>
            <p className="mt-5 text-sm text-slate-500">Email</p>
            <p className="mt-1 break-all font-semibold text-white">{user?.email || "Loading"}</p>
          </div>
          <button onClick={signOut} className="mt-5 inline-flex items-center justify-center gap-2 rounded-full border border-white/10 bg-white/[0.06] px-5 py-3 font-semibold text-slate-200 transition hover:bg-white/[0.1]">
            <LogOut size={18} />
            Sign out
          </button>
        </section>
      </div>
    </div>
  );
}
