import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Sparkles, Upload, X } from "lucide-react";
import { api } from "../services/api";
import type {
  AIClassifyResponse,
  AIDuplicateResponse,
  AIPriorityResponse,
  IssuePriority,
} from "../types";
import { PriorityBadge } from "./PriorityBadge";

interface Props {
  open: boolean;
  onClose: () => void;
  onCreated?: (issueId: string) => void;
}

export function IssueFormModal({ open, onClose, onCreated }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const queryClient = useQueryClient();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [locationId, setLocationId] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [priority, setPriority] = useState<IssuePriority | "">("");
  const [affectedUsers, setAffectedUsers] = useState("1");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [aiClassify, setAiClassify] = useState<AIClassifyResponse | null>(null);
  const [aiDuplicates, setAiDuplicates] = useState<AIDuplicateResponse["matches"]>([]);
  const [aiPriority, setAiPriority] = useState<AIPriorityResponse | null>(null);
  const [aiLoading, setAiLoading] = useState(false);

  const { data: categories = [] } = useQuery({
    queryKey: ["categories"],
    queryFn: api.categories,
    enabled: open,
  });
  const { data: locations = [] } = useQuery({
    queryKey: ["locations"],
    queryFn: api.locations,
    enabled: open,
  });

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  const runAiAssist = async () => {
    if (description.trim().length < 10) return;
    setAiLoading(true);
    try {
      const [cls, dups, prio] = await Promise.all([
        api.classifyText(title, description),
        api.detectDuplicates(title, description, locationId || null),
        api.recommendPriority({
          title,
          description,
          affected_users_count: Number(affectedUsers) || 1,
        }),
      ]);
      setAiClassify(cls);
      setAiDuplicates(dups.matches);
      setAiPriority(prio);

      if (!categoryId) {
        const matched = categories.find((c) => c.slug === cls.suggested_category_slug);
        if (matched) setCategoryId(matched.id);
      }
      if (!priority) {
        setPriority(prio.suggested_priority);
      }
    } catch {
      // AI assist is non-blocking
    } finally {
      setAiLoading(false);
    }
  };

  const createMutation = useMutation({
    mutationFn: async () => {
      const created = await api.createIssue({
        title: title.trim(),
        description: description.trim(),
        category_id: categoryId || null,
        location_id: locationId || null,
        priority: priority || null,
        affected_users_count: Math.max(1, Number(affectedUsers) || 1),
      });
      if (file) {
        await api.uploadAttachment(created.id, file, false);
      }
      return created;
    },
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["issues"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      setTitle("");
      setDescription("");
      setLocationId("");
      setCategoryId("");
      setPriority("");
      setAffectedUsers("1");
      setFile(null);
      setAiClassify(null);
      setAiDuplicates([]);
      setAiPriority(null);
      setError(null);
      onCreated?.(created.id);
      onClose();
    },
    onError: (err: Error) => setError(err.message),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (title.trim().length < 4) {
      setError("Please enter a concise title (at least 4 characters).");
      return;
    }
    if (description.trim().length < 10) {
      setError("Please describe the issue in at least 10 characters.");
      return;
    }
    createMutation.mutate();
  };

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="report-issue-heading"
      onClose={onClose}
      className="w-full max-w-2xl rounded-2xl border border-slate-200 bg-white p-0 shadow-2xl"
    >
      <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
        <div>
          <h1 id="report-issue-heading" className="text-lg font-semibold text-slate-900">
            Report Campus Issue
          </h1>
          <p className="text-xs text-slate-500">
            AI analyzes your description to suggest category, priority, and potential duplicates.
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close report dialog"
          className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-800"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4 p-6">
        {error && (
          <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}

        <div>
          <label htmlFor="issue-title" className="block text-sm font-medium text-slate-700">
            Issue Title <span aria-hidden="true" className="text-rose-600">*</span>
          </label>
          <input
            id="issue-title"
            name="title"
            type="text"
            required
            minLength={4}
            maxLength={200}
            autoFocus
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Ceiling fan in classroom 302 making unusual noise"
            className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-slate-900"
          />
        </div>

        <div>
          <div className="flex items-center justify-between">
            <label htmlFor="issue-desc" className="block text-sm font-medium text-slate-700">
              Detailed Description <span aria-hidden="true" className="text-rose-600">*</span>
            </label>
            <button
              type="button"
              onClick={runAiAssist}
              disabled={aiLoading || description.trim().length < 10}
              className="inline-flex items-center gap-1.5 rounded-md bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              {aiLoading ? "Analyzing..." : "Analyze with AI"}
            </button>
          </div>
          <textarea
            id="issue-desc"
            name="description"
            required
            minLength={10}
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            onBlur={runAiAssist}
            placeholder="Describe what is happening, safety hazards, and when it started..."
            className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-slate-900"
          />
        </div>

        {/* AI Suggestions Banner */}
        {(aiClassify || aiPriority || aiDuplicates.length > 0) && (
          <div aria-live="polite" className="space-y-3 rounded-xl border border-indigo-200 bg-indigo-50/60 p-4">
            {aiClassify && (
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-2 font-medium text-indigo-950">
                  <Sparkles className="h-4 w-4 text-indigo-600" aria-hidden="true" />
                  <span>
                    AI Category: <strong>{aiClassify.suggested_category_name}</strong> (
                    {Math.round(aiClassify.confidence * 100)}% confidence)
                  </span>
                </div>
                {aiPriority && (
                  <div className="flex items-center gap-1.5">
                    <span className="text-indigo-800">Suggested Priority:</span>
                    <PriorityBadge priority={aiPriority.suggested_priority} />
                  </div>
                )}
              </div>
            )}

            {aiDuplicates.length > 0 && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <p className="flex items-center gap-1.5 font-semibold">
                  <AlertTriangle className="h-4 w-4 text-amber-600" aria-hidden="true" />
                  Potential Duplicate Reports Found (you can still submit if distinct)
                </p>
                <ul className="mt-1.5 space-y-1">
                  {aiDuplicates.slice(0, 3).map((d) => (
                    <li key={d.issue_id} className="flex items-center justify-between gap-2">
                      <span className="truncate">• {d.title}</span>
                      <span className="shrink-0 rounded bg-amber-100 px-1.5 py-0.5 font-medium">
                        {Math.round(d.similarity * 100)}% match ({d.status.replace("_", " ")})
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="issue-location" className="block text-sm font-medium text-slate-700">
              Campus Location
            </label>
            <select
              id="issue-location"
              name="location_id"
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-slate-900"
            >
              <option value="">Select building / room...</option>
              {locations.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.building} — {loc.room} ({loc.floor})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="issue-category" className="block text-sm font-medium text-slate-700">
              Category (AI auto-fills if blank)
            </label>
            <select
              id="issue-category"
              name="category_id"
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-slate-900"
            >
              <option value="">Auto-detect with AI</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="issue-priority" className="block text-sm font-medium text-slate-700">
              Urgency / Priority
            </label>
            <select
              id="issue-priority"
              name="priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value as IssuePriority | "")}
              className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-slate-900"
            >
              <option value="">Recommend automatically</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
          </div>

          <div>
            <label htmlFor="issue-affected" className="block text-sm font-medium text-slate-700">
              Estimated Affected Users
            </label>
            <input
              id="issue-affected"
              name="affected_users_count"
              type="text"
              inputMode="numeric"
              pattern="[0-9]*"
              value={affectedUsers}
              onChange={(e) => setAffectedUsers(e.target.value.replace(/\D/g, "") || "1")}
              className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-slate-900"
            />
          </div>
        </div>

        <div>
          <label htmlFor="issue-photo" className="block text-sm font-medium text-slate-700">
            Supporting Photo or Document (PNG, JPG, WebP, PDF — max 5 MB)
          </label>
          <label
            htmlFor="issue-photo"
            className="mt-1.5 flex cursor-pointer items-center justify-between rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-600 hover:bg-slate-100"
          >
            <span className="flex items-center gap-2 truncate">
              <Upload className="h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
              {file ? file.name : "Choose an image or PDF attachment..."}
            </span>
            <input
              id="issue-photo"
              type="file"
              accept=".png,.jpg,.jpeg,.webp,.pdf"
              className="sr-only"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
        </div>

        <div className="flex items-center justify-end gap-3 border-t border-slate-100 pt-4">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={createMutation.isPending}
            className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {createMutation.isPending ? "Submitting..." : "Submit Issue"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
