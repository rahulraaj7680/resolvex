import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Clock,
  FileImage,
  History,
  MessageSquare,
  Sparkles,
  Star,
  Upload,
  UserCheck,
  X,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { api, openAuthenticatedAttachment } from "../services/api";
import type { IssuePriority, IssueStatus } from "../types";
import { PriorityBadge } from "./PriorityBadge";
import { StatusBadge } from "./StatusBadge";

interface Props {
  issueId: string | null;
  onClose: () => void;
}

export function IssueDetailDrawer({ issueId, onClose }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const [commentText, setCommentText] = useState("");
  const [isInternal, setIsInternal] = useState(false);
  const [staffId, setStaffId] = useState("");
  const [assignNotes, setAssignNotes] = useState("");
  const [rating, setRating] = useState(5);
  const [feedbackComment, setFeedbackComment] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (issueId && !dialog.open) {
      dialog.showModal();
    } else if (!issueId && dialog.open) {
      dialog.close();
    }
  }, [issueId]);

  const { data: issue, isLoading } = useQuery({
    queryKey: ["issue", issueId],
    queryFn: () => api.getIssue(issueId!),
    enabled: Boolean(issueId),
  });

  const { data: staffList = [] } = useQuery({
    queryKey: ["staff"],
    queryFn: api.staff,
    enabled: Boolean(issueId && user?.role === "admin"),
  });

  const refreshIssue = () => {
    queryClient.invalidateQueries({ queryKey: ["issue", issueId] });
    queryClient.invalidateQueries({ queryKey: ["issues"] });
    queryClient.invalidateQueries({ queryKey: ["assignments"] });
    queryClient.invalidateQueries({ queryKey: ["analytics-overview"] });
  };

  const updateMutation = useMutation({
    mutationFn: (payload: {
      status?: IssueStatus;
      priority?: IssuePriority;
      feedback_rating?: number;
      feedback_comment?: string;
      note?: string;
    }) => api.updateIssue(issueId!, payload),
    onSuccess: () => {
      setActionError(null);
      refreshIssue();
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const assignMutation = useMutation({
    mutationFn: () =>
      api.assignIssue({
        issue_id: issueId!,
        staff_id: staffId,
        notes: assignNotes || undefined,
      }),
    onSuccess: () => {
      setStaffId("");
      setAssignNotes("");
      setActionError(null);
      refreshIssue();
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const commentMutation = useMutation({
    mutationFn: () => api.addComment(issueId!, commentText, isInternal),
    onSuccess: () => {
      setCommentText("");
      setIsInternal(false);
      refreshIssue();
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) =>
      api.uploadAttachment(
        issueId!,
        file,
        user?.role === "staff" || user?.role === "admin"
      ),
    onSuccess: () => refreshIssue(),
    onError: (err: Error) => setActionError(err.message),
  });

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="issue-detail-title"
      onClose={onClose}
      className="w-full max-w-4xl rounded-2xl border border-slate-200 bg-white p-0 shadow-2xl"
    >
      <div className="flex items-start justify-between gap-4 border-b border-slate-200 px-6 py-4">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
            Issue Details
          </p>
          <h1 id="issue-detail-title" className="truncate text-lg font-bold text-slate-900">
            {issue?.title ?? "Loading..."}
          </h1>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close issue details"
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <div className="max-h-[78vh] overflow-y-auto p-6 space-y-6">
        {actionError && (
          <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {actionError}
          </div>
        )}

        {isLoading || !issue ? (
          <p className="py-10 text-center text-sm text-slate-500">Loading issue workspace...</p>
        ) : (
          <>
            {/* Status & Metadata Bar */}
            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
              <StatusBadge status={issue.status} />
              <PriorityBadge priority={issue.priority} />
              {issue.category_name && (
                <span className="rounded-md bg-white px-2.5 py-1 text-xs font-medium text-slate-700 border border-slate-200">
                  {issue.category_name}
                </span>
              )}
              {issue.location_label && (
                <span className="text-xs text-slate-600">{issue.location_label}</span>
              )}
              <span className="ml-auto flex items-center gap-1 text-xs text-slate-500">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                Reported {new Date(issue.created_at).toLocaleString()}
              </span>
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              {/* Left 2 Columns */}
              <div className="space-y-6 lg:col-span-2">
                <section aria-labelledby="desc-heading">
                  <h2 id="desc-heading" className="text-sm font-semibold text-slate-900">
                    Description
                  </h2>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-slate-700">
                    {issue.description}
                  </p>
                  <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">
                    <span>Reporter: <strong className="text-slate-700">{issue.reporter_name}</strong></span>
                    <span>Assigned Staff: <strong className="text-slate-700">{issue.assignee_name ?? "Unassigned"}</strong></span>
                    <span>Affected Users: <strong className="text-slate-700">{issue.affected_users_count}</strong></span>
                  </div>
                </section>

                {/* AI Insights Card */}
                {issue.latest_ai && (
                  <section
                    aria-labelledby="ai-heading"
                    className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-4"
                  >
                    <h2 id="ai-heading" className="flex items-center gap-1.5 text-sm font-semibold text-indigo-950">
                      <Sparkles className="h-4 w-4 text-indigo-600" aria-hidden="true" />
                      AI Classification &amp; Priority Analysis
                    </h2>
                    <div className="mt-2 grid grid-cols-1 gap-2 text-xs text-indigo-900 sm:grid-cols-2">
                      <div>
                        Suggested Category: <strong>{issue.latest_ai.suggested_category_name}</strong> (
                        {Math.round(issue.latest_ai.category_confidence * 100)}%)
                      </div>
                      <div>
                        Priority Score: <strong>{issue.latest_ai.priority_score}/100</strong> (
                        {issue.latest_ai.suggested_priority.toUpperCase()})
                      </div>
                    </div>
                    {issue.latest_ai.priority_reasons.length > 0 && (
                      <ul className="mt-2 list-disc pl-4 text-xs text-indigo-800 space-y-0.5">
                        {issue.latest_ai.priority_reasons.map((r, idx) => (
                          <li key={idx}>{r}</li>
                        ))}
                      </ul>
                    )}
                    {issue.latest_ai.potential_duplicates.length > 0 && (
                      <div className="mt-3 border-t border-indigo-200 pt-2 text-xs text-amber-900">
                        <p className="font-semibold">Potential Similar Issues:</p>
                        <ul className="mt-1 space-y-0.5">
                          {issue.latest_ai.potential_duplicates.map((d) => (
                            <li key={d.issue_id}>
                              • {d.title} ({Math.round(d.similarity * 100)}% similarity)
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </section>
                )}

                {/* Attachments */}
                <section aria-labelledby="attachments-heading">
                  <div className="flex items-center justify-between">
                    <h2 id="attachments-heading" className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                      <FileImage className="h-4 w-4 text-slate-500" aria-hidden="true" />
                      Attachments &amp; Resolution Evidence ({issue.attachments.length})
                    </h2>
                    <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50">
                      <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                      {user?.role === "staff" ? "Upload Evidence" : "Add Attachment"}
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.webp,.pdf"
                        className="sr-only"
                        onChange={(e) => {
                          const f = e.target.files?.[0];
                          if (f) uploadMutation.mutate(f);
                        }}
                      />
                    </label>
                  </div>
                  {issue.attachments.length === 0 ? (
                    <p className="mt-2 text-xs text-slate-500">No files uploaded yet.</p>
                  ) : (
                    <ul className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
                      {issue.attachments.map((att) => (
                        <li
                          key={att.id}
                          className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs"
                        >
                          <button
                            type="button"
                            onClick={() =>
                              openAuthenticatedAttachment(att.url, att.filename).catch((err: Error) =>
                                setActionError(err.message)
                              )
                            }
                            className="truncate text-left font-medium text-blue-600 hover:underline"
                          >
                            {att.filename}
                          </button>
                          {att.is_resolution_evidence && (
                            <span className="ml-2 shrink-0 rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-800">
                              Evidence
                            </span>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                </section>

                {/* Comments */}
                <section aria-labelledby="comments-heading">
                  <h2 id="comments-heading" className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                    <MessageSquare className="h-4 w-4 text-slate-500" aria-hidden="true" />
                    Discussion ({issue.comments.length})
                  </h2>
                  <div className="mt-3 space-y-2.5">
                    {issue.comments.map((c) => (
                      <div
                        key={c.id}
                        className={`rounded-lg border p-3 text-sm ${
                          c.is_internal
                            ? "border-amber-200 bg-amber-50/70"
                            : "border-slate-200 bg-white"
                        }`}
                      >
                        <div className="flex items-center justify-between text-xs text-slate-500">
                          <span className="font-semibold text-slate-800">
                            {c.author_name}{" "}
                            <span className="font-normal uppercase text-slate-400">
                              ({c.author_role})
                            </span>
                          </span>
                          <span>{new Date(c.created_at).toLocaleString()}</span>
                        </div>
                        <p className="mt-1 text-slate-700">{c.content}</p>
                        {c.is_internal && (
                          <span className="mt-1 inline-block text-[11px] font-medium text-amber-800">
                            Internal staff/admin note
                          </span>
                        )}
                      </div>
                    ))}
                  </div>

                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (commentText.trim()) commentMutation.mutate();
                    }}
                    className="mt-3 space-y-2"
                  >
                    <label htmlFor="comment-box" className="sr-only">
                      Add a comment
                    </label>
                    <textarea
                      id="comment-box"
                      rows={2}
                      value={commentText}
                      onChange={(e) => setCommentText(e.target.value)}
                      placeholder="Write a status update or question..."
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                    />
                    <div className="flex items-center justify-between">
                      {(user?.role === "admin" || user?.role === "staff") ? (
                        <label className="flex items-center gap-2 text-xs text-slate-600">
                          <input
                            type="checkbox"
                            checked={isInternal}
                            onChange={(e) => setIsInternal(e.target.checked)}
                            className="h-4 w-4 accent-blue-600"
                          />
                          Internal note (hidden from reporter)
                        </label>
                      ) : (
                        <span />
                      )}
                      <button
                        type="submit"
                        disabled={commentMutation.isPending || !commentText.trim()}
                        className="rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                      >
                        Post Comment
                      </button>
                    </div>
                  </form>
                </section>
              </div>

              {/* Right Column: Role Actions & Audit History */}
              <div className="space-y-6">
                {/* Admin Controls */}
                {user?.role === "admin" && (
                  <section className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-4">
                    <h2 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                      <UserCheck className="h-4 w-4 text-blue-600" aria-hidden="true" />
                      Admin Operations
                    </h2>

                    <div className="space-y-2">
                      <label htmlFor="assign-staff" className="block text-xs font-medium text-slate-700">
                        Assign Maintenance Staff
                      </label>
                      <select
                        id="assign-staff"
                        value={staffId}
                        onChange={(e) => setStaffId(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm"
                      >
                        <option value="">Select staff member...</option>
                        {staffList.map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.full_name} ({s.specialty ?? "General"})
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        placeholder="Assignment instructions..."
                        value={assignNotes}
                        onChange={(e) => setAssignNotes(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                      />
                      <button
                        type="button"
                        disabled={!staffId || assignMutation.isPending}
                        onClick={() => assignMutation.mutate()}
                        className="w-full rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                      >
                        {issue.assigned_to_id ? "Reassign Staff" : "Assign Staff"}
                      </button>
                    </div>

                    <div className="grid grid-cols-2 gap-2 border-t border-slate-200 pt-3">
                      <div>
                        <label htmlFor="admin-priority" className="block text-xs font-medium text-slate-700">
                          Priority
                        </label>
                        <select
                          id="admin-priority"
                          value={issue.priority}
                          onChange={(e) =>
                            updateMutation.mutate({ priority: e.target.value as IssuePriority })
                          }
                          className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                        >
                          <option value="low">Low</option>
                          <option value="medium">Medium</option>
                          <option value="high">High</option>
                          <option value="critical">Critical</option>
                        </select>
                      </div>
                      <div>
                        <label htmlFor="admin-status" className="block text-xs font-medium text-slate-700">
                          Status
                        </label>
                        <select
                          id="admin-status"
                          value={issue.status}
                          onChange={(e) =>
                            updateMutation.mutate({ status: e.target.value as IssueStatus })
                          }
                          className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs"
                        >
                          <option value="submitted">Submitted</option>
                          <option value="under_review">Under Review</option>
                          <option value="assigned">Assigned</option>
                          <option value="in_progress">In Progress</option>
                          <option value="resolved">Resolved</option>
                          <option value="closed">Closed</option>
                          <option value="rejected">Rejected</option>
                          <option value="reopened">Reopened</option>
                        </select>
                      </div>
                    </div>
                  </section>
                )}

                {/* Staff Controls */}
                {user?.role === "staff" && (
                  <section className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                    <h2 className="text-sm font-semibold text-slate-900">Maintenance Actions</h2>
                    <div className="flex flex-col gap-2">
                      {issue.status === "assigned" && (
                        <button
                          type="button"
                          onClick={() =>
                            updateMutation.mutate({
                              status: "in_progress",
                              note: "Maintenance work started",
                            })
                          }
                          className="rounded-lg bg-amber-600 px-3 py-2 text-xs font-semibold text-white hover:bg-amber-700"
                        >
                          Start Work (In Progress)
                        </button>
                      )}
                      {issue.status === "in_progress" && (
                        <button
                          type="button"
                          onClick={() =>
                            updateMutation.mutate({
                              status: "resolved",
                              note: "Marked resolved by maintenance staff",
                            })
                          }
                          className="rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
                        >
                          Mark Resolved
                        </button>
                      )}
                    </div>
                  </section>
                )}

                {/* Reporter Feedback / Reopen */}
                {(user?.role === "student" || user?.role === "faculty") &&
                  issue.status === "resolved" && (
                    <section className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 space-y-3">
                      <h2 className="flex items-center gap-1.5 text-sm font-semibold text-emerald-950">
                        <Star className="h-4 w-4 text-emerald-600" aria-hidden="true" />
                        Resolution Feedback
                      </h2>
                      <div className="space-y-2">
                        <label htmlFor="fb-rating" className="block text-xs font-medium text-slate-700">
                          Rating (1–5)
                        </label>
                        <select
                          id="fb-rating"
                          value={rating}
                          onChange={(e) => setRating(Number(e.target.value))}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                        >
                          <option value={5}>5 — Excellent</option>
                          <option value={4}>4 — Good</option>
                          <option value={3}>3 — Satisfactory</option>
                          <option value={2}>2 — Needs improvement</option>
                          <option value={1}>1 — Poor</option>
                        </select>
                        <input
                          type="text"
                          placeholder="Optional feedback comment..."
                          value={feedbackComment}
                          onChange={(e) => setFeedbackComment(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                        />
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() =>
                              updateMutation.mutate({
                                feedback_rating: rating,
                                feedback_comment: feedbackComment || undefined,
                              })
                            }
                            className="flex-1 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
                          >
                            Submit Feedback
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              updateMutation.mutate({
                                status: "reopened",
                                note: "Issue persists per reporter",
                              })
                            }
                            className="rounded-lg border border-orange-300 bg-white px-3 py-2 text-xs font-semibold text-orange-700 hover:bg-orange-50"
                          >
                            Reopen
                          </button>
                        </div>
                      </div>
                    </section>
                  )}

                {/* Audit History */}
                <section aria-labelledby="history-heading" className="rounded-xl border border-slate-200 p-4">
                  <h2 id="history-heading" className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                    <History className="h-4 w-4 text-slate-500" aria-hidden="true" />
                    Audit History
                  </h2>
                  <ol className="mt-3 space-y-3 border-l border-slate-200 pl-3">
                    {issue.history.map((h) => (
                      <li key={h.id} className="text-xs">
                        <p className="font-semibold text-slate-800">
                          {h.action.replace(/_/g, " ")}
                        </p>
                        {(h.old_value || h.new_value) && (
                          <p className="text-slate-600">
                            {h.old_value ? `${h.old_value} → ` : ""}
                            {h.new_value}
                          </p>
                        )}
                        {h.details && <p className="text-slate-500">{h.details}</p>}
                        <p className="mt-0.5 text-[11px] text-slate-400">
                          {h.actor_name} · {new Date(h.created_at).toLocaleString()}
                        </p>
                      </li>
                    ))}
                  </ol>
                </section>
              </div>
            </div>
          </>
        )}
      </div>
    </dialog>
  );
}
