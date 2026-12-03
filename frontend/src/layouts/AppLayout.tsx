import { useState, type ReactNode } from "react";
import { NavLink } from "react-router-dom";
import {
  BarChart3,
  ClipboardList,
  LayoutDashboard,
  LogOut,
  Plus,
  ShieldCheck,
  Wrench,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useNotificationWebSocket } from "../hooks/useWebSocket";
import type { NotificationItem } from "../types";
import { IssueDetailDrawer } from "../components/IssueDetailDrawer";
import { IssueFormModal } from "../components/IssueFormModal";
import { NotificationBell } from "../components/NotificationBell";

export function AppLayout({ children }: { children: ReactNode }) {
  const { user, token, logout } = useAuth();
  const [reportOpen, setReportOpen] = useState(false);
  const [selectedIssueId, setSelectedIssueId] = useState<string | null>(null);
  const [toast, setToast] = useState<NotificationItem | null>(null);

  useNotificationWebSocket(token, (notif) => {
    setToast(notif);
    window.setTimeout(() => setToast(null), 5000);
  });

  const navItems = [
    { to: "/", label: "Overview", icon: LayoutDashboard, show: true },
    { to: "/issues", label: "Issues", icon: ClipboardList, show: true },
    {
      to: "/assignments",
      label: "Assignments",
      icon: Wrench,
      show: user?.role === "admin" || user?.role === "staff",
    },
    {
      to: "/analytics",
      label: "Analytics",
      icon: BarChart3,
      show: user?.role === "admin",
    },
  ].filter((item) => item.show);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col md:flex-row">
      {/* Sidebar */}
      <aside className="w-full md:w-64 shrink-0 border-b md:border-b-0 md:border-r border-slate-200 bg-white">
        <div className="flex h-16 items-center gap-2.5 border-b border-slate-100 px-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm">
            <ShieldCheck className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <span className="text-base font-bold tracking-tight text-slate-900">ResolveX</span>
            <p className="text-[11px] text-slate-500">Smart Campus Ops</p>
          </div>
        </div>

        <nav aria-label="Primary" className="p-3 space-y-1 flex md:block overflow-x-auto gap-1">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium whitespace-nowrap transition ${
                  isActive
                    ? "bg-blue-50 text-blue-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="hidden md:block mt-auto border-t border-slate-100 p-4">
          <div className="rounded-xl bg-slate-50 p-3">
            <p className="truncate text-sm font-semibold text-slate-900">{user?.full_name}</p>
            <p className="truncate text-xs text-slate-500">{user?.email}</p>
            <span className="mt-2 inline-block rounded-full bg-blue-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-blue-800">
              {user?.role}
            </span>
          </div>
          <button
            type="button"
            onClick={logout}
            className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 sm:px-8">
          <div className="text-sm text-slate-600">
            Welcome back, <span className="font-semibold text-slate-900">{user?.full_name}</span>
          </div>
          <div className="flex items-center gap-3">
            {user?.role !== "staff" && (
              <button
                type="button"
                onClick={() => setReportOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                Report Issue
              </button>
            )}
            <NotificationBell onSelectIssue={(id) => setSelectedIssueId(id)} />
            <button
              type="button"
              onClick={logout}
              aria-label="Sign out"
              className="md:hidden inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 text-slate-700"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-8">{children}</main>
      </div>

      {/* Live Toast */}
      {toast && (
        <div
          role="status"
          aria-live="polite"
          className="fixed bottom-5 right-5 z-50 max-w-sm rounded-xl border border-blue-200 bg-white p-4 shadow-xl"
        >
          <p className="text-sm font-semibold text-slate-900">{toast.title}</p>
          <p className="mt-0.5 text-xs text-slate-600">{toast.message}</p>
        </div>
      )}

      <IssueFormModal
        open={reportOpen}
        onClose={() => setReportOpen(false)}
        onCreated={(id) => setSelectedIssueId(id)}
      />

      <IssueDetailDrawer
        issueId={selectedIssueId}
        onClose={() => setSelectedIssueId(null)}
      />
    </div>
  );
}
