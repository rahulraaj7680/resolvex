import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Clock, FolderKanban, Wrench } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { api } from "../services/api";
import { IssueDetailDrawer } from "../components/IssueDetailDrawer";
import { PriorityBadge } from "../components/PriorityBadge";
import { StatusBadge } from "../components/StatusBadge";

export function DashboardPage() {
  const { user } = useAuth();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: issues = [], isLoading } = useQuery({
    queryKey: ["issues"],
    queryFn: () => api.listIssues(),
  });

  const { data: overview } = useQuery({
    queryKey: ["analytics-overview"],
    queryFn: api.analyticsOverview,
    enabled: user?.role === "admin",
  });

  const openCount = issues.filter(
    (i) => !["resolved", "closed", "rejected"].includes(i.status)
  ).length;
  const resolvedCount = issues.filter(
    (i) => i.status === "resolved" || i.status === "closed"
  ).length;
  const criticalOrHigh = issues.filter(
    (i) => i.priority === "high" || i.priority === "critical"
  ).length;

  const cards =
    user?.role === "admin" && overview
      ? [
          { label: "Total Complaints", value: overview.total_issues, icon: FolderKanban, tone: "text-blue-600 bg-blue-50" },
          { label: "Pending Review", value: overview.pending_issues, icon: Clock, tone: "text-amber-600 bg-amber-50" },
          { label: "Active / In Progress", value: overview.in_progress_issues, icon: Wrench, tone: "text-indigo-600 bg-indigo-50" },
          { label: "Resolved / Closed", value: overview.resolved_issues, icon: CheckCircle2, tone: "text-emerald-600 bg-emerald-50" },
        ]
      : [
          { label: user?.role === "staff" ? "Assigned Tasks" : "My Submitted Issues", value: issues.length, icon: FolderKanban, tone: "text-blue-600 bg-blue-50" },
          { label: "Active / Open", value: openCount, icon: Clock, tone: "text-amber-600 bg-amber-50" },
          { label: "High / Critical", value: criticalOrHigh, icon: AlertTriangle, tone: "text-rose-600 bg-rose-50" },
          { label: "Resolved", value: resolvedCount, icon: CheckCircle2, tone: "text-emerald-600 bg-emerald-50" },
        ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {user?.role === "admin"
            ? "Campus Operations Overview"
            : user?.role === "staff"
            ? "Maintenance Workbench"
            : "My Campus Issue Tracker"}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {user?.role === "admin"
            ? "Monitor incoming campus complaints, AI triage recommendations, and resolution SLAs."
            : user?.role === "staff"
            ? "Review assigned maintenance tasks, update progress, and upload resolution evidence."
            : "Submit maintenance reports and follow real-time resolution updates."}
        </p>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(({ label, value, icon: Icon, tone }) => (
          <div
            key={label}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs flex items-center justify-between"
          >
            <div>
              <p className="text-xs font-medium text-slate-500">{label}</p>
              <p className="mt-1.5 text-3xl font-bold text-slate-900">{value}</p>
            </div>
            <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${tone}`}>
              <Icon className="h-5 w-5" aria-hidden="true" />
            </div>
          </div>
        ))}
      </div>

      {/* Recent Issues Table */}
      <section className="rounded-2xl border border-slate-200 bg-white shadow-xs overflow-hidden">
        <div className="border-b border-slate-100 px-6 py-4 flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900">Recent Issues</h2>
          <span className="text-xs text-slate-500">{issues.length} total</span>
        </div>

        {isLoading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading issues...</p>
        ) : issues.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">No issues found yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-6 py-3 font-medium">Issue</th>
                  <th className="px-4 py-3 font-medium">Category</th>
                  <th className="px-4 py-3 font-medium">Location</th>
                  <th className="px-4 py-3 font-medium">Priority</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Assignee</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {issues.slice(0, 8).map((iss) => (
                  <tr
                    key={iss.id}
                    onClick={() => setSelectedId(iss.id)}
                    className="cursor-pointer hover:bg-slate-50/80 transition"
                  >
                    <td className="px-6 py-3.5">
                      <p className="font-medium text-slate-900">{iss.title}</p>
                      <p className="text-xs text-slate-500 truncate max-w-md">{iss.description}</p>
                    </td>
                    <td className="px-4 py-3.5 text-xs text-slate-700">
                      {iss.category_name ?? "—"}
                    </td>
                    <td className="px-4 py-3.5 text-xs text-slate-600">
                      {iss.location_label ?? "—"}
                    </td>
                    <td className="px-4 py-3.5">
                      <PriorityBadge priority={iss.priority} />
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={iss.status} />
                    </td>
                    <td className="px-4 py-3.5 text-xs text-slate-700">
                      {iss.assignee_name ?? "Unassigned"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <IssueDetailDrawer issueId={selectedId} onClose={() => setSelectedId(null)} />
    </div>
  );
}
