import { AlertTriangle, ArrowDown, ArrowUp, Flame, Minus } from "lucide-react";
import type { IssuePriority } from "../types";

const PRIORITY_META: Record<
  IssuePriority,
  { label: string; classes: string; Icon: typeof Minus }
> = {
  low: {
    label: "Low",
    classes: "bg-slate-100 text-slate-700 border-slate-200",
    Icon: ArrowDown,
  },
  medium: {
    label: "Medium",
    classes: "bg-blue-50 text-blue-700 border-blue-200",
    Icon: Minus,
  },
  high: {
    label: "High",
    classes: "bg-amber-50 text-amber-800 border-amber-200",
    Icon: ArrowUp,
  },
  critical: {
    label: "Critical",
    classes: "bg-rose-50 text-rose-700 border-rose-200",
    Icon: Flame,
  },
};

export function PriorityBadge({ priority }: { priority: IssuePriority }) {
  const meta = PRIORITY_META[priority] ?? {
    label: priority,
    classes: "bg-slate-100 text-slate-700 border-slate-200",
    Icon: AlertTriangle,
  };
  const { Icon } = meta;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-semibold ${meta.classes}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{meta.label}</span>
    </span>
  );
}
