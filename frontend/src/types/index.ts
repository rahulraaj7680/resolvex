export type UserRole = "student" | "faculty" | "staff" | "admin";

export type IssueStatus =
  | "submitted"
  | "under_review"
  | "assigned"
  | "in_progress"
  | "resolved"
  | "closed"
  | "rejected"
  | "reopened";

export type IssuePriority = "low" | "medium" | "high" | "critical";

export type AssignmentStatus = "active" | "completed" | "reassigned";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  department_id?: string | null;
  specialty?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Department {
  id: string;
  name: string;
  code: string;
  description?: string | null;
}

export interface LocationItem {
  id: string;
  building: string;
  floor: string;
  room: string;
  zone?: string | null;
}

export interface CategoryItem {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  default_sla_hours: number;
}

export interface AIAnalysis {
  id: string;
  suggested_category_slug: string;
  suggested_category_name: string;
  category_confidence: number;
  suggested_priority: IssuePriority;
  priority_score: number;
  priority_reasons: string[];
  potential_duplicates: Array<{
    issue_id: string;
    title: string;
    status: string;
    similarity: number;
    location_label?: string | null;
  }>;
  created_at: string;
}

export interface CommentItem {
  id: string;
  issue_id: string;
  author_id: string;
  author_name?: string | null;
  author_role?: UserRole | null;
  content: string;
  is_internal: boolean;
  created_at: string;
}

export interface AttachmentItem {
  id: string;
  issue_id: string;
  uploaded_by_id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  is_resolution_evidence: boolean;
  url: string;
  created_at: string;
}

export interface IssueHistoryItem {
  id: string;
  action: string;
  old_value?: string | null;
  new_value?: string | null;
  details?: string | null;
  actor_name?: string | null;
  created_at: string;
}

export interface AssignmentItem {
  id: string;
  issue_id: string;
  issue_title?: string | null;
  issue_status?: IssueStatus | null;
  issue_priority?: IssuePriority | null;
  staff_id: string;
  staff_name?: string | null;
  assigned_by_id: string;
  status: AssignmentStatus;
  deadline?: string | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface IssueItem {
  id: string;
  title: string;
  description: string;
  status: IssueStatus;
  priority: IssuePriority;
  affected_users_count: number;
  reporter_id: string;
  reporter_name?: string | null;
  category_id?: string | null;
  category_name?: string | null;
  location_id?: string | null;
  location_label?: string | null;
  assigned_to_id?: string | null;
  assignee_name?: string | null;
  due_at?: string | null;
  resolved_at?: string | null;
  feedback_rating?: number | null;
  feedback_comment?: string | null;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  latest_ai?: AIAnalysis | null;
}

export interface IssueDetail extends IssueItem {
  comments: CommentItem[];
  attachments: AttachmentItem[];
  history: IssueHistoryItem[];
  assignments: AssignmentItem[];
}

export interface NotificationItem {
  id: string;
  issue_id?: string | null;
  title: string;
  message: string;
  kind: string;
  is_read: boolean;
  created_at: string;
}

export interface AIClassifyResponse {
  suggested_category_slug: string;
  suggested_category_name: string;
  confidence: number;
  explanation: string;
  candidates: Array<{ slug: string; name: string; confidence: number }>;
}

export interface AIDuplicateResponse {
  matches: Array<{
    issue_id: string;
    title: string;
    status: string;
    priority: string;
    similarity: number;
    location_label?: string | null;
    created_at: string;
  }>;
}

export interface AIPriorityResponse {
  suggested_priority: IssuePriority;
  score: number;
  reasons: string[];
}

export interface AnalyticsOverview {
  total_issues: number;
  pending_issues: number;
  in_progress_issues: number;
  resolved_issues: number;
  overdue_issues: number;
  avg_resolution_hours: number;
  status_breakdown: Record<string, number>;
  priority_breakdown: Record<string, number>;
}

export interface CategoryMetric {
  category: string;
  count: number;
  resolved: number;
  avg_resolution_hours: number;
}

export interface ResolutionAnalytics {
  avg_resolution_hours: number;
  sla_compliance_rate: number;
  by_department: Array<{ department: string; count: number }>;
  staff_performance: Array<{
    staff_id: string;
    staff_name: string;
    specialty?: string | null;
    assigned_count: number;
    resolved_count: number;
    avg_resolution_hours: number;
  }>;
  recurring_clusters: Array<{
    category: string;
    building: string;
    count: number;
    latest_title: string;
  }>;
}
