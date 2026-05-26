"use client";

import { useEffect, useState } from "react";

const API_URL = "http://localhost:8000";

interface Draft {
  id: string;
  projectName: string;
  activityDate: string;
  durationMinutes: number;
  description: string;
  auditStatus: "pending" | "clean" | "flagged";
  status: "pending_review" | "confirmed" | "discarded";
  source?: string;
  clickupStatus?: string;
}

// Map ClickUp status to step/color
const STATUS_CONFIG: Record<string, { label: string; color: string; step: number; totalSteps: number }> = {
  "backlog": { label: "Backlog", color: "bg-gray-400", step: 1, totalSteps: 5 },
  "to do": { label: "To Do", color: "bg-blue-400", step: 2, totalSteps: 5 },
  "doing": { label: "Doing", color: "bg-amber-400", step: 3, totalSteps: 5 },
  "in progress": { label: "In Progress", color: "bg-amber-400", step: 3, totalSteps: 5 },
  "in review": { label: "In Review", color: "bg-purple-400", step: 4, totalSteps: 5 },
  "review": { label: "Review", color: "bg-purple-400", step: 4, totalSteps: 5 },
  "waiting to deploy [dev]": { label: "Deploy (Dev)", color: "bg-indigo-400", step: 4, totalSteps: 5 },
  "done": { label: "Done", color: "bg-green-500", step: 5, totalSteps: 5 },
  "complete": { label: "Complete", color: "bg-green-500", step: 5, totalSteps: 5 },
  "closed": { label: "Closed", color: "bg-gray-600", step: 5, totalSteps: 5 },
};

function getStatusConfig(status: string) {
  return STATUS_CONFIG[status.toLowerCase()] || { label: status, color: "bg-gray-400", step: 1, totalSteps: 5 };
}

export default function DashboardPage() {
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { fetchAll(); }, []);

  const fetchAll = async () => {
    setLoading(true);
    setError(null);
    const allDrafts: Draft[] = [];

    try {
      const [calRes, cuRes] = await Promise.allSettled([
        fetch(`${API_URL}/v1/calendar/drafts`, { method: "POST" }),
        fetch(`${API_URL}/v1/clickup/drafts`, { method: "POST" }),
      ]);

      if (calRes.status === "fulfilled" && calRes.value.ok) {
        const data = await calRes.value.json();
        allDrafts.push(...data.map((d: any) => ({
          id: d.id, projectName: d.project_name, activityDate: d.activity_date,
          durationMinutes: d.duration_minutes, description: d.description,
          auditStatus: d.audit_status, status: d.status, source: "calendar",
        })));
      }
      if (cuRes.status === "fulfilled" && cuRes.value.ok) {
        const data = await cuRes.value.json();
        allDrafts.push(...data.map((d: any) => ({
          id: d.id, projectName: d.project_name, activityDate: d.activity_date,
          durationMinutes: d.duration_minutes, description: d.description,
          auditStatus: d.audit_status, status: d.status, source: "clickup",
          clickupStatus: d.clickup_status || "",
        })));
      }

      // Save to DB for persistence
      if (allDrafts.length > 0) {
        await fetch(`${API_URL}/v1/db/drafts/save`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(allDrafts.map(d => ({
            id: d.id, project_name: d.projectName, activity_date: d.activityDate,
            duration_minutes: d.durationMinutes, description: d.description,
            source: d.source || "manual", clickup_status: d.clickupStatus || null,
            audit_status: d.auditStatus, status: d.status,
          }))),
        }).catch(() => {});
      }

      // Read back from DB (to get correct IDs)
      const dbRes = await fetch(`${API_URL}/v1/db/drafts`);
      if (dbRes.ok) {
        const dbData = await dbRes.json();
        if (dbData.length > 0) {
          setDrafts(dbData.map((d: any) => ({
            id: d.id, projectName: d.project_name, activityDate: d.activity_date,
            durationMinutes: d.duration_minutes, description: d.description,
            auditStatus: d.audit_status, status: d.status,
            source: d.source, clickupStatus: d.clickup_status || "",
          })));
        } else {
          setDrafts(allDrafts);
        }
      } else {
        setDrafts(allDrafts);
      }
    } catch {
      // Fallback: try reading from DB
      try {
        const dbRes = await fetch(`${API_URL}/v1/db/drafts`);
        if (dbRes.ok) {
          const dbData = await dbRes.json();
          setDrafts(dbData.map((d: any) => ({
            id: d.id, projectName: d.project_name, activityDate: d.activity_date,
            durationMinutes: d.duration_minutes, description: d.description,
            auditStatus: d.audit_status, status: d.status,
            source: d.source, clickupStatus: d.clickup_status || "",
          })));
        } else {
          setError("Cannot connect to API");
        }
      } catch {
        setError("Cannot connect to API");
      }
    }
    setLoading(false);
  };

  const handleConfirm = (id: string) => {
    setDrafts(prev => prev.map(d => d.id === id ? { ...d, status: "confirmed" as const } : d));
    fetch(`${API_URL}/v1/db/drafts/${id}/confirm`, { method: "POST" }).catch(() => {});
  };

  const handleDiscard = (id: string) => {
    setDrafts(prev => prev.map(d => d.id === id ? { ...d, status: "discarded" as const } : d));
    fetch(`${API_URL}/v1/db/drafts/${id}/discard`, { method: "POST" }).catch(() => {});
  };

  const handleConfirmAll = () => {
    setDrafts(prev => prev.map(d => d.status === "pending_review" ? { ...d, status: "confirmed" as const } : d));
  };

  const activeDrafts = drafts.filter(d => d.status !== "discarded");
  const confirmed = drafts.filter(d => d.status === "confirmed");
  const pending = drafts.filter(d => d.status === "pending_review");
  const totalHours = activeDrafts.reduce((s, d) => s + d.durationMinutes, 0) / 60;
  const projects = [...new Set(activeDrafts.map(d => d.projectName))];

  return (
    <div className="flex-1 overflow-y-auto">
      {/* Top Bar */}
      <header className="flex items-center justify-between border-b border-gray-200 bg-white px-6 py-4">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-xs text-gray-500">Today&apos;s timesheet overview</p>
        </div>
        <div className="flex items-center gap-3">
          {pending.length > 0 && (
            <button
              onClick={handleConfirmAll}
              className="flex items-center gap-2 rounded-lg border border-green-300 bg-green-50 px-4 py-2 text-sm font-medium text-green-700 transition hover:bg-green-100"
            >
              ✓ Confirm All ({pending.length})
            </button>
          )}
          <button
            onClick={fetchAll}
            disabled={loading}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700 disabled:opacity-50"
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" /></svg>
            {loading ? "Syncing..." : "Sync Now"}
          </button>
        </div>
      </header>

      <div className="p-6">
        {error && (
          <div className="mb-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>
        )}

        {/* Stats Cards */}
        <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard label="Total Hours" value={`${totalHours.toFixed(1)}h`} icon="⏱" color="blue" />
          <StatCard label="Tasks" value={String(activeDrafts.length)} icon="📋" color="purple" />
          <StatCard label="Confirmed" value={String(confirmed.length)} icon="✅" color="green" />
          <StatCard label="Pending" value={String(pending.length)} icon="⏳" color="amber" />
        </div>

        {/* Project Progress */}
        {projects.length > 0 && (
          <div className="mb-6 rounded-xl border border-gray-200 bg-white p-5">
            <h2 className="mb-4 text-sm font-semibold text-gray-700">Project Distribution</h2>
            <div className="space-y-3">
              {projects.map(project => {
                const projectDrafts = activeDrafts.filter(d => d.projectName === project);
                const hours = projectDrafts.reduce((s, d) => s + d.durationMinutes, 0) / 60;
                const percent = totalHours > 0 ? (hours / totalHours) * 100 : 0;
                return (
                  <div key={project}>
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-gray-700">{project}</span>
                      <span className="text-gray-500">{hours.toFixed(1)}h ({percent.toFixed(0)}%)</span>
                    </div>
                    <div className="mt-1 h-2 w-full rounded-full bg-gray-100">
                      <div className="h-2 rounded-full bg-blue-500 transition-all" style={{ width: `${percent}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Task Board */}
        <div className="rounded-xl border border-gray-200 bg-white">
          <div className="flex items-center justify-between border-b border-gray-100 px-5 py-4">
            <h2 className="text-sm font-semibold text-gray-700">Today&apos;s Tasks</h2>
            <div className="flex gap-2">
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-medium text-amber-700">
                {pending.length} pending
              </span>
              <span className="rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-medium text-green-700">
                {confirmed.length} confirmed
              </span>
            </div>
          </div>

          {activeDrafts.length === 0 && !loading ? (
            <div className="p-10 text-center text-sm text-gray-400">
              No tasks today. Click &quot;Sync Now&quot; to fetch from Calendar &amp; ClickUp.
            </div>
          ) : (
            <div className="divide-y divide-gray-50">
              {activeDrafts.map(draft => {
                const statusCfg = draft.clickupStatus ? getStatusConfig(draft.clickupStatus) : null;
                return (
                  <div key={draft.id} className="flex items-center gap-4 px-5 py-3.5 transition hover:bg-gray-50">
                    {/* Status indicator */}
                    <div className={`h-2.5 w-2.5 rounded-full ${
                      draft.status === "confirmed" ? "bg-green-500" : "bg-amber-400"
                    }`} />

                    {/* Source icon */}
                    <span className="text-base">
                      {draft.source === "clickup" ? "✅" : "📅"}
                    </span>

                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <p className="truncate text-sm font-medium text-gray-800">{draft.description}</p>
                      <div className="mt-1 flex items-center gap-2">
                        <span className="text-xs text-gray-400">{draft.projectName}</span>
                        {/* ClickUp Status Badge */}
                        {statusCfg && (
                          <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium text-white ${statusCfg.color}`}>
                            {statusCfg.label}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Duration */}
                    <span className="rounded-md bg-gray-100 px-2 py-1 text-xs font-medium text-gray-600">
                      {draft.durationMinutes >= 60
                        ? `${Math.floor(draft.durationMinutes / 60)}h ${draft.durationMinutes % 60 > 0 ? `${draft.durationMinutes % 60}m` : ""}`
                        : `${draft.durationMinutes}m`}
                    </span>

                    {/* Actions */}
                    {draft.status === "pending_review" && (
                      <div className="flex gap-1.5">
                        <button
                          onClick={() => handleConfirm(draft.id)}
                          className="rounded-md bg-green-50 px-2.5 py-1 text-xs font-medium text-green-700 transition hover:bg-green-100"
                        >
                          Confirm
                        </button>
                        <button
                          onClick={() => handleDiscard(draft.id)}
                          className="rounded-md px-2.5 py-1 text-xs font-medium text-gray-400 transition hover:bg-red-50 hover:text-red-600"
                        >
                          ✕
                        </button>
                      </div>
                    )}
                    {draft.status === "confirmed" && (
                      <span className="rounded-md bg-green-50 px-2.5 py-1 text-xs font-medium text-green-600">
                        ✓ Done
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, icon, color }: { label: string; value: string; icon: string; color: string }) {
  const colors = {
    blue: "bg-blue-50 text-blue-700",
    purple: "bg-purple-50 text-purple-700",
    green: "bg-green-50 text-green-700",
    amber: "bg-amber-50 text-amber-700",
  };
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs text-gray-500">{label}</p>
          <p className="mt-1 text-2xl font-bold text-gray-900">{value}</p>
        </div>
        <div className={`flex h-10 w-10 items-center justify-center rounded-lg text-lg ${colors[color as keyof typeof colors]}`}>
          {icon}
        </div>
      </div>
    </div>
  );
}
