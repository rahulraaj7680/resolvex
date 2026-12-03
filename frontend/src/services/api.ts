import type {
  AIClassifyResponse,
  AIDuplicateResponse,
  AIPriorityResponse,
  AnalyticsOverview,
  AssignmentItem,
  AttachmentItem,
  CategoryItem,
  CategoryMetric,
  CommentItem,
  Department,
  IssueDetail,
  IssueItem,
  IssuePriority,
  IssueStatus,
  LocationItem,
  NotificationItem,
  ResolutionAnalytics,
  User,
  UserRole,
} from "../types";

const TOKEN_KEY = "resolvex_token";
const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

export function resolveBackendUrl(path: string): string {
  if (!path) return path;
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
}

export async function openAuthenticatedAttachment(path: string, filename: string): Promise<void> {
  const token = getStoredToken();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(resolveBackendUrl(path), { headers });
  if (!res.ok) {
    throw new Error(`Unable to open attachment (${res.status})`);
  }
  const blob = await res.blob();
  const blobUrl = URL.createObjectURL(blob);
  const win = window.open(blobUrl, "_blank", "noopener,noreferrer");
  if (!win) {
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = filename;
    a.click();
  }
  window.setTimeout(() => URL.revokeObjectURL(blobUrl), 60_000);
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}/api/v1${path}`, { ...options, headers });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (typeof err?.detail === "string") detail = err.detail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  // Auth
  login: (email: string, password: string) =>
    apiRequest<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  register: (payload: {
    email: string;
    full_name: string;
    password: string;
    role: Extract<UserRole, "student" | "faculty">;
    department_id?: string | null;
  }) =>
    apiRequest<{ access_token: string; user: User }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  me: () => apiRequest<User>("/auth/me"),

  // Metadata
  departments: () => apiRequest<Department[]>("/meta/departments"),
  locations: () => apiRequest<LocationItem[]>("/meta/locations"),
  categories: () => apiRequest<CategoryItem[]>("/meta/categories"),
  staff: () => apiRequest<User[]>("/meta/staff"),

  // Issues
  listIssues: (params?: { status?: string; priority?: string; search?: string }) => {
    const q = new URLSearchParams();
    if (params?.status) q.set("status", params.status);
    if (params?.priority) q.set("priority", params.priority);
    if (params?.search) q.set("search", params.search);
    const qs = q.toString();
    return apiRequest<IssueItem[]>(`/issues${qs ? `?${qs}` : ""}`);
  },

  getIssue: (id: string) => apiRequest<IssueDetail>(`/issues/${id}`),

  createIssue: (payload: {
    title: string;
    description: string;
    category_id?: string | null;
    location_id?: string | null;
    priority?: IssuePriority | null;
    affected_users_count?: number;
  }) =>
    apiRequest<IssueDetail>("/issues", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateIssue: (
    id: string,
    payload: {
      status?: IssueStatus;
      priority?: IssuePriority;
      category_id?: string;
      feedback_rating?: number;
      feedback_comment?: string;
      note?: string;
    }
  ) =>
    apiRequest<IssueDetail>(`/issues/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  addComment: (id: string, content: string, is_internal = false) =>
    apiRequest<CommentItem>(`/issues/${id}/comments`, {
      method: "POST",
      body: JSON.stringify({ content, is_internal }),
    }),

  uploadAttachment: (id: string, file: File, isResolutionEvidence = false) => {
    const form = new FormData();
    form.append("file", file);
    form.append("is_resolution_evidence", String(isResolutionEvidence));
    return apiRequest<AttachmentItem>(`/issues/${id}/attachments`, {
      method: "POST",
      body: form,
    });
  },

  // Assignments
  listAssignments: () => apiRequest<AssignmentItem[]>("/assignments"),
  assignIssue: (payload: { issue_id: string; staff_id: string; notes?: string; deadline?: string }) =>
    apiRequest<AssignmentItem>("/assignments", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // AI
  classifyText: (title: string, description: string) =>
    apiRequest<AIClassifyResponse>("/ai/classify", {
      method: "POST",
      body: JSON.stringify({ title, description }),
    }),
  detectDuplicates: (title: string, description: string, location_id?: string | null) =>
    apiRequest<AIDuplicateResponse>("/ai/duplicates", {
      method: "POST",
      body: JSON.stringify({ title, description, location_id }),
    }),
  recommendPriority: (payload: {
    title: string;
    description: string;
    category_slug?: string | null;
    affected_users_count?: number;
  }) =>
    apiRequest<AIPriorityResponse>("/ai/priority", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Notifications
  listNotifications: () => apiRequest<NotificationItem[]>("/notifications"),
  markNotificationRead: (id: string) =>
    apiRequest<NotificationItem>(`/notifications/${id}/read`, { method: "PATCH" }),
  markAllNotificationsRead: () =>
    apiRequest<void>("/notifications/read-all", { method: "POST" }),

  // Analytics (Admin)
  analyticsOverview: () => apiRequest<AnalyticsOverview>("/analytics/overview"),
  analyticsCategories: () => apiRequest<CategoryMetric[]>("/analytics/categories"),
  analyticsResolution: () => apiRequest<ResolutionAnalytics>("/analytics/resolution-time"),
};
