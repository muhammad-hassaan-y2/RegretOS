"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { Activity, ChevronsLeft, ChevronsRight, History, LayoutDashboard, LogOut, Menu, Settings, Sparkles, SlidersHorizontal, X } from "lucide-react";
import { apiRequest, clearAuthSession, User } from "@/lib/api";

const navItems = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/baseline", label: "Baseline", icon: SlidersHorizontal },
  { href: "/dashboard/check-in", label: "Check-in", icon: Activity },
  { href: "/dashboard/simulate", label: "Simulate", icon: Sparkles },
  { href: "/dashboard/history", label: "History", icon: History },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

export function DashboardShell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [desktopCollapsed, setDesktopCollapsed] = useState(false);

  useEffect(() => {
    let active = true;

    apiRequest<User>("/auth/me", { auth: true })
      .then((profile) => {
        if (active) {
          setUser(profile);
        }
      })
      .catch(() => {
        if (active) {
          router.replace("/auth/sign-up?reason=session");
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [router]);

  async function signOut() {
    await clearAuthSession();
    router.push("/");
  }

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  return (
    <main className="min-h-screen bg-[#030712] text-white">
      <div className="landing-grid-bg pointer-events-none fixed inset-0 opacity-25" />
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_20%_0%,rgba(34,211,238,0.12),transparent_28%),radial-gradient(circle_at_86%_4%,rgba(139,92,246,0.10),transparent_30%)]" />

      <MobileHeader onOpen={() => setMobileOpen(true)} onSignOut={signOut} />
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button className="absolute inset-0 bg-slate-950/70 backdrop-blur-sm" aria-label="Close menu" onClick={() => setMobileOpen(false)} />
          <aside className="absolute left-0 top-0 flex h-full w-[min(86vw,22rem)] flex-col border-r border-white/10 bg-slate-950 p-5 shadow-2xl">
            <div className="flex items-center justify-between gap-4">
              <Brand collapsed={false} />
              <button onClick={() => setMobileOpen(false)} className="grid h-10 w-10 place-items-center rounded-xl border border-white/10 bg-white/[0.04] text-slate-300 transition hover:text-white" aria-label="Close menu">
                <X size={18} />
              </button>
            </div>
            <DashboardNav pathname={pathname} />
            <UserPanel user={user} onSignOut={signOut} />
          </aside>
        </div>
      )}

      <div className="relative z-10 mx-auto flex min-h-screen w-full max-w-[1500px]">
        <aside className={`sticky top-0 hidden h-screen shrink-0 flex-col border-r border-white/10 bg-[#050b18]/88 py-5 backdrop-blur-xl transition-[width,padding] duration-300 lg:flex ${desktopCollapsed ? "w-[88px] px-3" : "w-[244px] px-4"}`}>
          <div className="flex items-center justify-between gap-2">
            <Brand collapsed={desktopCollapsed} />
            <button
              onClick={() => setDesktopCollapsed((value) => !value)}
              className="grid h-9 w-9 shrink-0 place-items-center rounded-xl border border-white/10 bg-white/[0.04] text-slate-400 transition hover:bg-white/[0.08] hover:text-white"
              aria-label={desktopCollapsed ? "Expand sidebar" : "Collapse sidebar"}
              title={desktopCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {desktopCollapsed ? <ChevronsRight size={17} /> : <ChevronsLeft size={17} />}
            </button>
          </div>
          <DashboardNav pathname={pathname} collapsed={desktopCollapsed} />
          <UserPanel user={user} onSignOut={signOut} collapsed={desktopCollapsed} />
        </aside>

        <section className="min-w-0 flex-1 p-4 pt-24 sm:p-8 sm:pt-28 lg:p-10">
          {loading ? (
            <div className="grid min-h-[60vh] place-items-center">
              <div className="rounded-2xl border border-white/10 bg-white/[0.05] px-6 py-4 text-slate-300">Loading Regret OS...</div>
            </div>
          ) : (
            children
          )}
        </section>
      </div>
    </main>
  );
}

function MobileHeader({ onOpen, onSignOut }: { onOpen: () => void; onSignOut: () => void }) {
  return (
    <header className="fixed inset-x-0 top-0 z-30 border-b border-white/10 bg-slate-950/86 px-4 py-3 backdrop-blur-xl lg:hidden">
      <div className="mx-auto flex max-w-[1500px] items-center justify-between gap-3">
        <button onClick={onOpen} className="grid h-10 w-10 place-items-center rounded-xl border border-white/10 bg-white/[0.04] text-slate-200" aria-label="Open menu">
          <Menu size={20} />
        </button>
        <Brand collapsed={false} />
        <button onClick={onSignOut} className="grid h-10 w-10 place-items-center rounded-xl border border-white/10 bg-white/[0.04] text-slate-300 transition hover:text-white" aria-label="Sign out">
          <LogOut size={18} />
        </button>
      </div>
    </header>
  );
}

function Brand({ collapsed }: { collapsed: boolean }) {
  return (
    <Link href="/" className={`flex min-w-0 items-center gap-2.5 px-1 ${collapsed ? "justify-center" : ""}`} title="Regret OS">
      <img src="/regret-os-logo.svg" alt="Regret OS" className="h-10 w-10 shrink-0 rounded-xl shadow-[0_0_28px_rgba(34,211,238,0.16)]" />
      <span className={`min-w-0 transition ${collapsed ? "pointer-events-none hidden opacity-0" : "opacity-100"}`}>
        <span className="block truncate text-sm font-semibold tracking-[0.08em] text-white">Regret OS</span>
        <span className="block truncate text-xs text-slate-500">Futures analyst</span>
      </span>
    </Link>
  );
}

function DashboardNav({ pathname, collapsed = false }: { pathname: string; collapsed?: boolean }) {
  return (
    <nav className={`mt-7 grid flex-1 content-start gap-1.5 overflow-y-auto ${collapsed ? "" : "pr-1"}`}>
      {navItems.map((item) => {
        const active = pathname === item.href;
        const Icon = item.icon;
        return (
          <Link
            key={item.href}
            href={item.href}
            title={item.label}
            className={`group relative flex min-h-10 items-center rounded-xl py-2.5 text-sm font-medium transition ${collapsed ? "justify-center px-2" : "gap-3 px-3"} ${
              active
                ? "bg-white/[0.08] text-white ring-1 ring-cyan-300/20"
                : "text-slate-400 hover:bg-white/[0.045] hover:text-slate-100"
            }`}
          >
            <span className={`absolute left-0 top-2 bottom-2 w-0.5 rounded-full transition ${active ? "bg-cyan-300" : "bg-transparent"}`} />
            <Icon size={17} className={active ? "text-cyan-100" : "text-slate-500 transition group-hover:text-slate-200"} />
            <span className={`truncate transition ${collapsed ? "hidden" : ""}`}>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}

function UserPanel({ user, onSignOut, collapsed = false }: { user: User | null; onSignOut: () => void; collapsed?: boolean }) {
  return (
    <div className="mt-5 border-t border-white/10 pt-4">
      <div className={`flex min-w-0 items-center gap-3 ${collapsed ? "justify-center" : ""}`}>
        <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-cyan-300/10 text-sm font-semibold text-cyan-100">
          {(user?.name || "R").slice(0, 1).toUpperCase()}
        </span>
        <div className={`min-w-0 ${collapsed ? "hidden" : ""}`}>
          <p className="truncate text-sm font-semibold text-white">{user?.name || "Loading"}</p>
          <p className="truncate text-xs text-slate-500">{user?.email || "Checking session"}</p>
        </div>
      </div>
      <button onClick={onSignOut} title="Sign out" className={`mt-3 flex w-full items-center rounded-xl py-2 text-sm font-medium text-slate-400 transition hover:bg-white/[0.045] hover:text-white ${collapsed ? "justify-center px-2" : "gap-2 px-3"}`}>
        <LogOut size={15} />
        <span className={collapsed ? "hidden" : ""}>Sign out</span>
      </button>
    </div>
  );
}
