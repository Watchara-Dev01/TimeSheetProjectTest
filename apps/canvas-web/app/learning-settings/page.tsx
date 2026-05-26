"use client";

import { useEffect, useState } from "react";

const API_URL = "http://localhost:8000";

interface AuditEntry {
  id: string;
  occurred_at: string;
  event_type: string;
  target_kind: string;
  target_id: string;
  actor_kind: string;
}

interface Integration {
  source: string;
  displayName: string;
  icon: string;
  status: "connected" | "checking" | "error";
  detail: string;
}

export default function SettingsPage() {
  const [tab, setTab] = useState<"connections" | "audit" | "system">("connections");
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [integrations, setIntegrations] = useState<Integration[]>([
    { source: "google_calendar", displayName: "Google Calendar", icon: "📅", status: "checking", detail: "Checking..." },
    { source: "clickup", displayName: "ClickUp", icon: "✅", status: "checking", detail: "Checking..." },
  ]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    checkConnections();
    fetchLogs();
  }, []);

  const checkConnections = async () => {
    try {
      const calRes = await fetch(`${API_URL}/v1/calendar/events`);
      if (calRes.ok) {
        const events = await calRes.json();
        setIntegrations(prev => prev.map(i => i.source === "google_calendar"
          ? { ...i, status: "connected" as const, detail: `${events.length} events today` }
          : i
        ));
      } else {
        setIntegrations(prev => prev.map(i => i.source === "google_calendar"
          ? { ...i, status: "error" as const, detail: "Not connected — run: python scripts/test_calendar.py" }
          : i
        ));
      }
    } catch {
      setIntegrations(prev => prev.map(i => i.source === "google_calendar"
        ? { ...i, status: "error" as const, detail: "API not reachable" }
        : i
      ));
    }

    try {
      const cuRes = await fetch(`${API_URL}/v1/clickup/teams`);
      if (cuRes.ok) {
        const teams = await cuRes.json();
        const teamNames = teams.map((t: any) => t.name).join(", ");
        setIntegrations(prev => prev.map(i => i.source === "clickup"
          ? { ...i, status: "connected" as const, detail: `Workspaces: ${teamNames}` }
          : i
        ));
      } else {
        setIntegrations(prev => prev.map(i => i.source === "clickup"
          ? { ...i, status: "error" as const, detail: "API key invalid" }
          : i
        ));
      }
    } catch {
      setIntegrations(prev => prev.map(i => i.source === "clickup"
        ? { ...i, status: "error" as const, detail: "API not reachable" }
        : i
      ));
    }
  };

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/v1/db/audit-logs`);
      if (res.ok) setLogs(await res.json());
    } catch {}
    setLoading(false);
  };

  const statusConfig = {
    connected: { bg: "bg-green-100 text-green-700", label: "Connected" },
    checking: { bg: "bg-gray-100 text-gray-500", label: "Checking..." },
    error: { bg: "bg-red-100 text-red-700", label: "Error" },
  };

  const eventConfig: Record<string, { icon: string; color: string }> = {
    "draft.confirmed": { icon: "✅", color: "text-green-600" },
    "draft.discarded": { icon: "🗑️", color: "text-red-600" },
    "entry.approved": { icon: "👍", color: "text-blue-600" },
    "entry.rejected": { icon: "👎", color: "text-red-600" },
  };

  return (
    <div className="flex-1 overflow-y-auto">
      <header className="border-b border-gray-200 bg-white px-6 py-4">
        <h1 className="text-xl font-bold text-gray-900">Settings</h1>
        <p className="text-xs text-gray-500">Integrations, audit log, and system info</p>
      </header>

      {/* Tabs */}
      <div className="border-b border-gray-200 bg-white px-6">
        <div className="flex gap-6">
          {[
            { key: "connections", label: "Connections" },
            { key: "audit", label: "Audit Log" },
            { key: "system", label: "System" },
          ].map(t => (
            <button
              key={t.key}
              onClick={() => setTab(t.key as any)}
              className={`border-b-2 py-3 text-sm font-medium transition ${
                tab === t.key
                  ? "border-blue-600 text-blue-600"
                  : "border-transparent text-gray-500 hover:text-gray-700"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <div className="p-6">
        <div className="mx-auto max-w-3xl">

          {/* Connections Tab */}
          {tab === "connections" && (
            <div className="space-y-4">
              {integrations.map(integration => (
                <div key={integration.source} className="rounded-xl border border-gray-200 bg-white p-5">
                  <div className="flex items-center gap-4">
                    <span className="text-3xl">{integration.icon}</span>
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <h3 className="text-sm font-semibold text-gray-900">{integration.displayName}</h3>
                        <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${statusConfig[integration.status].bg}`}>
                          {statusConfig[integration.status].label}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-gray-500">{integration.detail}</p>
                    </div>
                    {integration.status === "connected" && (
                      <div className="flex h-8 w-8 items-center justify-center rounded-full bg-green-100">
                        <span className="text-green-600">✓</span>
                      </div>
                    )}
                  </div>
                </div>
              ))}

              <button onClick={checkConnections} className="w-full rounded-lg border border-gray-300 py-2 text-sm text-gray-600 hover:bg-gray-50">
                ↻ Re-check connections
              </button>
            </div>
          )}

          {/* Audit Log Tab */}
          {tab === "audit" && (
            <div className="rounded-xl border border-gray-200 bg-white">
              <div className="flex items-center justify-between border-b border-gray-100 px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-gray-700">Audit Log</h2>
                  <p className="text-xs text-gray-400">Immutable record of all actions</p>
                </div>
                <button onClick={fetchLogs} className="text-xs text-blue-600 hover:underline">Refresh</button>
              </div>

              {logs.length === 0 ? (
                <div className="p-8 text-center text-sm text-gray-400">
                  No activity yet.
                </div>
              ) : (
                <div className="divide-y divide-gray-50">
                  {logs.map(log => {
                    const cfg = eventConfig[log.event_type] || { icon: "📝", color: "text-gray-600" };
                    return (
                      <div key={log.id} className="flex items-center gap-3 px-5 py-3">
                        <span className="text-base">{cfg.icon}</span>
                        <div className="flex-1 min-w-0">
                          <p className={`text-sm font-medium ${cfg.color}`}>{log.event_type}</p>
                          <p className="text-xs text-gray-400">
                            {log.target_kind}:{log.target_id.slice(0, 8)}... · by {log.actor_kind}
                          </p>
                        </div>
                        <span className="text-xs text-gray-400">
                          {new Date(log.occurred_at).toLocaleString("th-TH", { hour: "2-digit", minute: "2-digit", day: "2-digit", month: "short" })}
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {/* System Tab */}
          {tab === "system" && (
            <div className="rounded-xl border border-gray-200 bg-white p-5">
              <h2 className="text-sm font-semibold text-gray-700">System Info</h2>
              <div className="mt-4 space-y-3 text-xs">
                <div className="flex justify-between border-b border-gray-50 pb-2"><span className="text-gray-500">API Server</span><span className="font-mono text-gray-800">localhost:8000 (Docker)</span></div>
                <div className="flex justify-between border-b border-gray-50 pb-2"><span className="text-gray-500">Database</span><span className="font-mono text-gray-800">PostgreSQL 16 (localhost:5432)</span></div>
                <div className="flex justify-between border-b border-gray-50 pb-2"><span className="text-gray-500">Calendar</span><span className="font-mono text-gray-800">Google OAuth</span></div>
                <div className="flex justify-between border-b border-gray-50 pb-2"><span className="text-gray-500">ClickUp</span><span className="font-mono text-gray-800">API Key (pk_312...)</span></div>
                <div className="flex justify-between border-b border-gray-50 pb-2"><span className="text-gray-500">AI Model</span><span className="font-mono text-gray-800">Mock (Bedrock not connected)</span></div>
                <div className="flex justify-between"><span className="text-gray-500">Version</span><span className="font-mono text-gray-800">v1.1.0</span></div>
              </div>
            </div>
          )}

        </div>
      </div>
    </div>
  );
}
