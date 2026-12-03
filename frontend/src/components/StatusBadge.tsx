import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Eye,
  RotateCcw,
  UserCheck,
  Wrench,
  XCircle,
} from "lucide-react";
import type { IssueStatus } from "../types";

const STATUS_META: Record<
  IssueStatus,
  { label: string; classes: string; Icon: typeof Clock }
> = {
  submitted: {
    label: "Submitted",
    classes: "bg-slate-100 text-slate-700 border-slate-300",
    Icon: Clock,
  },
  under_review: {
    label: "Under Review",
    classes: "bg-indigo-50 text-indigo-700 border-indigo-200",
    Icon: Eye,
  },
  assigned: {
    label: "Assigned",
    classes: "bg-sky-50 text-sky-700 border-sky-200",
    Icon: UserCheck,
  },
  in_progress: {
    label: "In Progress",
    classes: "bg-amber-50 text-amber-800 border-amber-200",
    Icon: Wrench,
  },
  resolved: {
    label: "Resolved",
    classes: "bg-emerald-50 text-emerald-700 border-emerald-200",
    Icon: CheckCircle2,
  },
  closed: {
    label: "Closed",
    classes: "bg-slate-200 text-slate-800 border-slate-300",
    Icon: CheckCircle2,
  },
  rejected: {
    label: "Rejected",
    classes: "bg-rose-50 text-rose-700 border-rose-200",
    Icon: XCircle,
  },
  reopened: {
    label: "Reopened",
    classes: "bg-orange-50 text-orange-800 border-orange-200",
    Icon: RotateCcw,
  },
};

export function StatusBadge({ status }: { status: IssueStatus }) {
  const meta = STATUS_META[status] ?? {
    label: status,
    classes: "bg-slate-100 text-slate-700 border-slate-300",
    Icon: AlertCircle,
  };
  const { Icon } = meta;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${meta.classes}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{meta.label}</span>
    </span>
  );
}
