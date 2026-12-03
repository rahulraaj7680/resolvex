import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertOctagon, CheckCircle2, Clock, Gauge, Layers } from "lucide-react";
import { api } from "../services/api";

const CHART_COLORS = ["#2563eb", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6"];

export function AnalyticsPage() {
  const { data: overview } = useQuery({
    queryKey: ["analytics-overview"],
    queryFn: api.analyticsOverview,
  });
  const { data: categories = [] } = useQuery({
    queryKey: ["analytics-categories"],
    queryFn: api.analyticsCategories,
  });
  const { data: resolution } = useQuery({
    queryKey: ["analytics-resolution"],
    queryFn: api.analyticsResolution,
  });

  const priorityData = overview
    ? Object.entries(overview.priority_breakdown).map(([name, value]) => ({
        name: name.toUpperCase(),
        value,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Campus Analytics Dashboard
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Resolution performance, SLA compliance, staff productivity, and recurring issue hotspots.
        </p>
      </div>

      {/* Top KPI Cards */}
      {overview && resolution && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Total Issues</span>
              <Layers className="h-4 w-4 text-blue-600" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">{overview.total_issues}</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Pending</span>
              <Clock className="h-4 w-4 text-amber-600" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">{overview.pending_issues}</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Resolved</span>
              <CheckCircle2 className="h-4 w-4 text-emerald-600" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">{overview.resolved_issues}</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Avg Resolution</span>
              <Gauge className="h-4 w-4 text-indigo-600" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">
              {overview.avg_resolution_hours}h
            </p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>SLA Compliance</span>
              <AlertOctagon className="h-4 w-4 text-rose-600" aria-hidden="true" />
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">
              {resolution.sla_compliance_rate}%
            </p>
          </div>
        </div>
      )}

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-semibold text-slate-900">
            Category-wise Complaint Distribution
          </h2>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categories} margin={{ top: 10, right: 10, left: -15, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} interval={0} angle={-18} textAnchor="end" height={55} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" name="Total" fill="#2563eb" radius={[6, 6, 0, 0]} />
                <Bar dataKey="resolved" name="Resolved" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-semibold text-slate-900">
            Priority &amp; Department Breakdown
          </h2>
          <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 items-center">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={priorityData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={78}
                    paddingAngle={3}
                  >
                    {priorityData.map((_, idx) => (
                      <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <ul className="space-y-2 text-xs">
              <li className="font-semibold text-slate-700 uppercase tracking-wide">
                By Department
              </li>
              {resolution?.by_department.map((d) => (
                <li
                  key={d.department}
                  className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2"
                >
                  <span className="truncate text-slate-700">{d.department}</span>
                  <span className="ml-2 font-bold text-slate-900">{d.count}</span>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </div>

      {/* Staff Performance & Recurring Hotspots */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-semibold text-slate-900">Staff Performance</h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Technician</th>
                  <th className="py-2">Assigned</th>
                  <th className="py-2">Resolved</th>
                  <th className="py-2">Avg Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {resolution?.staff_performance.map((s) => (
                  <tr key={s.staff_id}>
                    <td className="py-3">
                      <p className="font-medium text-slate-900">{s.staff_name}</p>
                      <p className="text-xs text-slate-500">{s.specialty ?? "General"}</p>
                    </td>
                    <td className="py-3 font-medium">{s.assigned_count}</td>
                    <td className="py-3 font-medium text-emerald-700">{s.resolved_count}</td>
                    <td className="py-3 text-slate-600">{s.avg_resolution_hours}h</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="text-base font-semibold text-slate-900">Recurring Campus Issues</h2>
          <ul className="mt-4 space-y-3">
            {resolution?.recurring_clusters.map((c, idx) => (
              <li
                key={idx}
                className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 p-3.5"
              >
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-slate-900">
                    {c.building} · {c.category}
                  </p>
                  <p className="truncate text-xs text-slate-500">Latest: {c.latest_title}</p>
                </div>
                <span className="ml-3 shrink-0 rounded-full bg-indigo-100 px-2.5 py-1 text-xs font-bold text-indigo-800">
                  {c.count} {c.count === 1 ? "report" : "reports"}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
