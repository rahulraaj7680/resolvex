import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, Sparkles } from "lucide-react";
import { api } from "../services/api";
import { IssueDetailDrawer } from "../components/IssueDetailDrawer";
import { PriorityBadge } from "../components/PriorityBadge";
import { StatusBadge } from "../components/StatusBadge";

export function IssuesPage() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { data: issues = [], isLoading } = useQuery({
    queryKey: ["issues", statusFilter, priorityFilter, search],
    queryFn: () =>
      api.listIssues({
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
        search: search.trim() || undefined,
      }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Campus Issues</h1>
        <p className="mt-1 text-sm text-slate-600">
          Search, filter, and inspect complaint status, AI analysis, and audit trails.
        </p>
      </div>

      {/* Semantic <search> landmark for filters */}
      <search>
        <form
          onSubmit={(e) => e.preventDefault()}
          className="grid grid-cols-1 gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-4"
        >
          <div className="sm:col-span-2 relative">
            <label htmlFor="issue-search" className="sr-only">
              Search issues
            </label>
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="issue-search"
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search title or description..."
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="filter-status" className="sr-only">
              Filter by status
            </label>
            <select
              id="filter-status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All statuses</option>
              <option value="submitted">Submitted</option>
              <option value="under_review">Under Review</option>
              <option value="assigned">Assigned</option>
              <option value="in_progress">In Progress</option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
              <option value="reopened">Reopened</option>
            </select>
          </div>

          <div>
            <label htmlFor="filter-priority" className="sr-only">
              Filter by priority
            </label>
            <select
              id="filter-priority"
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">All priorities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>
        </form>
      </search>

      {isLoading ? (
        <p className="py-12 text-center text-sm text-slate-500">Loading issues...</p>
      ) : issues.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-sm text-slate-500">
          No matching issues found.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {issues.map((iss) => (
            <button
              key={iss.id}
              type="button"
              onClick={() => setSelectedId(iss.id)}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-xs transition hover:border-blue-300 hover:shadow-md"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={iss.status} />
                  <PriorityBadge priority={iss.priority} />
                  {iss.category_name && (
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                      {iss.category_name}
                    </span>
                  )}
                </div>
                <h2 className="mt-3 text-base font-semibold text-slate-900">{iss.title}</h2>
                <p className="mt-1 line-clamp-2 text-sm text-slate-600">{iss.description}</p>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
                <span>{iss.location_label ?? "Campus-wide"}</span>
                {iss.latest_ai && (
                  <span className="inline-flex items-center gap-1 text-indigo-700 font-medium">
                    <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                    AI {Math.round(iss.latest_ai.category_confidence * 100)}%
                  </span>
                )}
              </div>
            </button>
          ))}
        </div>
      )}

      <IssueDetailDrawer issueId={selectedId} onClose={() => setSelectedId(null)} />
    </div>
  );
}
