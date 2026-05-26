"use client";

import { useEffect, useState } from "react";

const API_URL = "http://localhost:8000";

interface ProjectSummary {
  project_name: string;
  total_minutes: number;
  entry_count: number;
  approved_count: number;
}

export default function InsightsPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [entries, setEntries] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/v1/db/entries`);
      if (res.ok) {
        const data = await res.json();
        setEntries(data);

        // Group by project
        const grouped: Record<string, ProjectSummary> = {};
        for (const e of data) {
          if (!grouped[e.project_name]) {
            grouped[e.project_name] = { project_name: e.project_name, total_minutes: 0, entry_count: 0, approved_count: 0 };
          }
          grouped[e.project_name].total_minutes += e.duration_minutes;
          grouped[e.project_name].entry_count += 1;
          if (e.status === "approved") grouped[e.project_name].approved_count += 1;
        }
        setProjects(Object.values(grouped));
      }
    } catch {}
    setLoading(false);
  };

  const totalHours = entries.reduce((s, e) => s + e.duration_minutes, 0) / 60;
  const approvedCount = entries.filter(e => e.status === "approved").length;

  return (
    <div className="flex-1 overflow-y-auto">
      <header className="flex items-center justify-between border-b border-gray-200 bg-white px-6 py-4">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Analytics</h1>
          <p className="text-xs text-gray-500">Timesheet insights from confirmed &amp; approved entries (DB)</p>
        </div>
        <button onClick={fetchData} disabled={loading} className="rounded-lg border border-gray-300 px-4 py-2 text-sm text-gray-700 hover:bg-gray-50">
          {loading ? "Loading..." : "↻ Refresh"}
        </button>
      </header>

      <div className="p-6">
        {/* Stats */}
        <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <p className="text-xs text-gray-500">Total Hours</p>
            <p className="mt-1 text-2xl font-bold text-gray-900">{totalHours.toFixed(1)}h</p>
          </div>
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <p className="text-xs text-gray-500">Total Entries</p>
            <p className="mt-1 text-2xl font-bold text-blue-600">{entries.length}</p>
          </div>
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <p className="text-xs text-gray-500">Approved</p>
            <p className="mt-1 text-2xl font-bold text-green-600">{approvedCount}</p>
          </div>
          <div className="rounded-xl border border-gray-200 bg-white p-4">
            <p className="text-xs text-gray-500">Projects</p>
            <p className="mt-1 text-2xl font-bold text-purple-600">{projects.length}</p>
          </div>
        </div>

        {/* Project Breakdown */}
        <div className="mb-6 rounded-xl border border-gray-200 bg-white p-5">
          <h2 className="mb-4 text-sm font-semibold text-gray-700">Hours by Project</h2>
          {projects.length === 0 ? (
            <p className="text-sm text-gray-400">No data yet. Confirm drafts from Dashboard first.</p>
          ) : (
            <div className="space-y-3">
              {projects.map(p => {
                const hours = p.total_minutes / 60;
                const percent = totalHours > 0 ? (hours / totalHours) * 100 : 0;
                return (
                  <div key={p.project_name}>
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-gray-700">{p.project_name}</span>
                      <span className="text-gray-500">{hours.toFixed(1)}h · {p.entry_count} entries · {p.approved_count} approved</span>
                    </div>
                    <div className="mt-1 h-2.5 w-full rounded-full bg-gray-100">
                      <div className="h-2.5 rounded-full bg-blue-500 transition-all" style={{ width: `${percent}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Recent Entries */}
        <div className="rounded-xl border border-gray-200 bg-white">
          <div className="border-b border-gray-100 px-5 py-4">
            <h2 className="text-sm font-semibold text-gray-700">Recent Entries</h2>
          </div>
          {entries.length === 0 ? (
            <div className="p-8 text-center text-sm text-gray-400">No entries yet.</div>
          ) : (
            <div className="divide-y divide-gray-50">
              {entries.slice(0, 20).map((e: any) => (
                <div key={e.id} className="flex items-center gap-3 px-5 py-3">
                  <div className={`h-2 w-2 rounded-full ${e.status === "approved" ? "bg-green-500" : e.status === "rejected" ? "bg-red-500" : "bg-yellow-400"}`} />
                  <div className="flex-1 min-w-0">
                    <p className="truncate text-sm text-gray-800">{e.description}</p>
                    <p className="text-xs text-gray-400">{e.project_name} · {e.activity_date}</p>
                  </div>
                  <span className="text-xs text-gray-500">{e.duration_minutes >= 60 ? `${Math.floor(e.duration_minutes/60)}h` : `${e.duration_minutes}m`}</span>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${e.status === "approved" ? "bg-green-100 text-green-700" : e.status === "rejected" ? "bg-red-100 text-red-700" : "bg-yellow-100 text-yellow-700"}`}>
                    {e.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
