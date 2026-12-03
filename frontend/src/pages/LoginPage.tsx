import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BellRing, ShieldCheck, Sparkles, Wrench } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { api } from "../services/api";

const HIGHLIGHTS = [
  {
    icon: Sparkles,
    title: "AI Triage & Duplicate Detection",
    desc: "Automatic category classification, explainable priority scoring, and similar-issue matching.",
  },
  {
    icon: Wrench,
    title: "Role-Based Maintenance Workflows",
    desc: "Dedicated portals for Students, Faculty, Maintenance Staff, and Campus Administrators.",
  },
  {
    icon: BellRing,
    title: "Real-Time WebSocket Updates",
    desc: "Instant alerts when complaints are assigned, updated, or resolved with audit logs.",
  },
];

export function LoginPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<"student" | "faculty">("student");
  const [departmentId, setDepartmentId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const { data: departments = [] } = useQuery({
    queryKey: ["departments"],
    queryFn: api.departments,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          email,
          full_name: fullName,
          password,
          role,
          department_id: departmentId || null,
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-blue-950 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid grid-cols-1 lg:grid-cols-2 overflow-hidden rounded-2xl bg-white shadow-2xl">
        {/* Left Brand Panel */}
        <section className="flex flex-col justify-between bg-slate-900 p-8 text-white">
          <div>
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600">
                <ShieldCheck className="h-6 w-6 text-white" aria-hidden="true" />
              </div>
              <span className="text-xl font-bold tracking-tight">ResolveX</span>
            </div>
            <h1 className="mt-8 text-2xl font-bold leading-snug">
              Smart Campus Issue Reporting &amp; Resolution Platform
            </h1>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              Centralized campus maintenance management with intelligent triage, transparent SLA
              tracking, and real-time resolution updates.
            </p>
          </div>

          <ul className="mt-8 space-y-4">
            {HIGHLIGHTS.map(({ icon: Icon, title, desc }) => (
              <li key={title} className="flex items-start gap-3">
                <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-800 text-blue-400">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </div>
                <div>
                  <p className="text-sm font-semibold text-white">{title}</p>
                  <p className="text-xs leading-relaxed text-slate-400">{desc}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>

        {/* Right Form Panel */}
        <section className="p-8">
          <div className="flex rounded-lg bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`flex-1 rounded-md py-2 text-sm font-medium transition ${
                mode === "login" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className={`flex-1 rounded-md py-2 text-sm font-medium transition ${
                mode === "register" ? "bg-white text-slate-900 shadow-sm" : "text-slate-600"
              }`}
            >
              Create Account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {error && (
              <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
                {error}
              </div>
            )}

            {mode === "register" && (
              <>
                <div>
                  <label htmlFor="full-name" className="block text-sm font-medium text-slate-700">
                    Full Name
                  </label>
                  <input
                    id="full-name"
                    name="full_name"
                    type="text"
                    required
                    minLength={2}
                    autoComplete="name"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g., Ananya Verma"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2.5"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="reg-role" className="block text-sm font-medium text-slate-700">
                      Campus Role
                    </label>
                    <select
                      id="reg-role"
                      value={role}
                      onChange={(e) => setRole(e.target.value as "student" | "faculty")}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
                    >
                      <option value="student">Student</option>
                      <option value="faculty">Faculty</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="reg-dept" className="block text-sm font-medium text-slate-700">
                      Department
                    </label>
                    <select
                      id="reg-dept"
                      value={departmentId}
                      onChange={(e) => setDepartmentId(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
                    >
                      <option value="">Optional...</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.code}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </>
            )}

            <div>
              <label htmlFor="auth-email" className="block text-sm font-medium text-slate-700">
                Campus Email
              </label>
              <input
                id="auth-email"
                name="email"
                type="email"
                required
                autoComplete="email"
                autoCapitalize="none"
                spellCheck={false}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@campus.edu"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2.5"
              />
            </div>

            <div>
              <label htmlFor="auth-password" className="block text-sm font-medium text-slate-700">
                Password
              </label>
              <input
                id="auth-password"
                name="password"
                type="password"
                required
                minLength={6}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2.5"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
            >
              {submitting
                ? "Please wait..."
                : mode === "login"
                ? "Sign In to ResolveX"
                : "Create Campus Account"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
