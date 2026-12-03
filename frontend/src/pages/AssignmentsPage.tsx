import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Calendar, Wrench } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { api } from "../services/api";
import { IssueDetailDrawer } from "../components/IssueDetailDrawer";
import { PriorityBadge } from "../components/PriorityBadge";
import { StatusBadge } from "../components/StatusBadge";

export function AssignmentsPage() {
  const { user } = useAuth();
  const [selectedIssueId, setSelectedIssueId] = useState<string | null>(null);

  const { data: assignments = [], isLoading } = useQuery({
    queryKey: ["assignments"],
    queryFn: api.listAssignments,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {user?.role === "admin" ? "Staff Assignment Queue" : "My Assigned Tasks"}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          {user?.role === "admin"
            ? "Track active maintenance dispatches, deadlines, and reassignments."
            : "Click any assignment to update work status, comment, or upload resolution evidence."}
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white shadow-xs overflow-hidden">
        {isLoading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading assignments...</p>
        ) : assignments.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500">
            <Wrench className="mx-auto mb-2 h-8 w-8 text-slate-300" aria-hidden="true" />
            No assignments recorded yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-6 py-3 font-medium">Issue</th>
                  <th className="px-4 py-3 font-medium">Assigned Staff</th>
                  <th className="px-4 py-3 font-medium">Priority</th>
                  <th className="px-4 py-3 font-medium">Issue Status</th>
                  <th className="px-4 py-3 font-medium">Assignment</th>
                  <th className="px-4 py-3 font-medium">Deadline</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {assignments.map((asg) => (
                  <tr
                    key={asg.id}
                    onClick={() => setSelectedIssueId(asg.issue_id)}
                    className="cursor-pointer hover:bg-slate-50 transition"
                  >
                    <td className="px-6 py-4">
                      <p className="font-medium text-slate-900">{asg.issue_title ?? asg.issue_id}</p>
                      {asg.notes && <p className="text-xs text-slate-500">{asg.notes}</p>}
                    </td>
                    <td className="px-4 py-4 text-xs font-medium text-slate-700">
                      {asg.staff_name ?? "—"}
                    </td>
                    <td className="px-4 py-4">
                      {asg.issue_priority && <PriorityBadge priority={asg.issue_priority} />}
                    </td>
                    <td className="px-4 py-4">
                      {asg.issue_status && <StatusBadge status={asg.issue_status} />}
                    </td>
                    <td className="px-4 py-4">
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium capitalize text-slate-700">
                        {asg.status}
                      </span>
                    </td>
                    <td className="px-4 py-4 text-xs text-slate-600">
                      {asg.deadline ? (
                        <span className="inline-flex items-center gap-1">
                          <Calendar className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                          {new Date(asg.deadline).toLocaleDateString()}
                        </span>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <IssueDetailDrawer issueId={selectedIssueId} onClose={() => setSelectedIssueId(null)} />
    </div>
  );
}
