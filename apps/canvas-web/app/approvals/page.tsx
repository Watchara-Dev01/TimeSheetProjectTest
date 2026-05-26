"use client";

import { useEffect, useState } from "react";

const API_URL = "http://localhost:8000";

interface Entry {
  id: string;
  draft_id: string;
  project_name: string;
  activity_date: string;
  duration_minutes: number;
  description: string;
  status: "confirmed" | "approved" | "rejected";
  confirmed_at: string;
}

export default function ApprovalsPage() {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [rejectingId, setRejectingId] = useState<string | null>(null);

  useEffect(() => { fetchEntries(); }, []);

  const fetchEntries = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_URL}/v1/db/entries`);
      if (res.ok) {
        const data = await res.json();
        setEntries(data);
      }
    } catch {}
    setLoading(false);
  };

  const awaitingItems = entries.filter(e => e.status === "confirmed");
  const allSelected = awaitingItems.length > 0 && awaitingItems.every(e => selected.has(e.id));

  const toggleSelect = (id: string) => {
    setSelected(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  };

  const toggleSelectAll = () => {
    if (allSelected) setSelected(new Set());
    else setSelected(new Set(awaitingItems.map(e => e.id)));
  };

  const handleApprove = async (id: string) => {
    await fetch(`${API_URL}/v1/db/entries/${id}/approve`, { method: "POST" });
    setEntries(prev => prev.map(e => e.id === id ? { ...e, status: "approved" as const } : e));
    setSelected(prev => { const next = new Set(prev); next.delete(id); return next; });
  };

  const handleApproveSelected = async () => {
    for (const id of selected) {
      await fetch(`${API_URL}/v1/db/entries/${id}/approve`, { method: "POST" });
    }
    setEntries(prev => prev.map(e => selected.has(e.id) ? { ...e, status: "approved" as const } : e));
    setSelected(new Set());
  };

  const handleReject = async (id: string) => {
    if (!rejectReason.trim()) return;
    await fetch(`${API_URL}/v1/db/entries/${id}/reject?reason=${encodeURIComponent(rejectReason)}`, { method: "POST" });
    setEntries(prev => prev.map(e => e.id === id ? { ...e, status: "rejected" as const } : e));
    setRejectingId(null);
    setRejectReason("");
  };

  const formatDuration = (minutes: number) => {
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    return h > 0 ? `${h}h ${m > 0 ? `${m}m` : ""}` : `${m}m`;
  };

  const statusConfig = {
    confirmed: { bg: "bg-yellow-100 text-yellow-800", label: "Pending Approval" },
    approved: { bg: "bg-green-100 text-green-800", label: "Approved" },
    rejected: { bg: "bg-red-100 text-red-800", label: "Rejected" },
  };

  return (
    <div className="flex-1 overflow-y-auto">
      {/* Top Bar */}
      <header className="flex items-center justify-between border-b border-gray-200 bg-white px-6 py-4">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Approvals</h1>
          <p className="text-xs text-gray-500">Review and approve team timesheet entries (data from DB)</p>
        </div>
        <div className="flex items-center gap-3">
          {selected.size > 0 && (
            <button
              onClick={handleApproveSelected}
              className="flex items-center gap-2 rounded-lg bg-green-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-green-700"
            >
              ✓ Approve Selected ({selected.size})
            </button>
          )}
          <button
            onClick={fetchEntries}
            disabled={loading}
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50"
          >
            {loading ? "Loading..." : "↻ Refresh"}
          </button>
        </div>
      </header>

      <div className="p-6">
        {/* Stats */}
        <div className="mb-6 grid grid-cols-3 gap-4">
          <div className="rounded-xl border border-gray-200 bg-white p-4 text-center">
            <p className="text-2xl font-bold text-yellow-600">{entries.filter(e => e.status === "confirmed").length}</p>
            <p className="text-xs text-gray-500">Pending</p>
          </div>
          <div className="rounded-xl border border-gray-200 bg-white p-4 text-center">
            <p className="text-2xl font-bold text-green-600">{entries.filter(e => e.status === "approved").length}</p>
            <p className="text-xs text-gray-500">Approved</p>
          </div>
          <div className="rounded-xl border border-gray-200 bg-white p-4 text-center">
            <p className="text-2xl font-bold text-red-600">{entries.filter(e => e.status === "rejected").length}</p>
            <p className="text-xs text-gray-500">Rejected</p>
          </div>
        </div>

        {/* Table */}
        <div className="rounded-xl border border-gray-200 bg-white">
          {/* Header with Select All */}
          <div className="flex items-center gap-4 border-b border-gray-100 px-5 py-3">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={toggleSelectAll}
                className="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span className="text-xs font-medium text-gray-500">
                {allSelected ? "Deselect All" : "Select All"}
              </span>
            </label>
            <div className="flex-1" />
            <span className="text-xs text-gray-400">{awaitingItems.length} entries awaiting approval</span>
          </div>

          {entries.length === 0 ? (
            <div className="p-10 text-center text-sm text-gray-400">
              No entries yet. Employees need to confirm drafts first.
            </div>
          ) : (
            <div className="divide-y divide-gray-50">
              {entries.map(entry => (
                <div key={entry.id} className={`flex items-start gap-4 px-5 py-4 transition ${selected.has(entry.id) ? "bg-blue-50" : "hover:bg-gray-50"}`}>
                  {/* Checkbox */}
                  {entry.status === "confirmed" ? (
                    <input
                      type="checkbox"
                      checked={selected.has(entry.id)}
                      onChange={() => toggleSelect(entry.id)}
                      className="mt-1 h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                  ) : <div className="w-4" />}

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-gray-900">{entry.description}</span>
                    </div>
                    <div className="mt-1 flex items-center gap-3 text-xs text-gray-400">
                      <span>{entry.project_name}</span>
                      <span>•</span>
                      <span>{entry.activity_date}</span>
                      <span>•</span>
                      <span>{formatDuration(entry.duration_minutes)}</span>
                      <span>•</span>
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${statusConfig[entry.status].bg}`}>
                        {statusConfig[entry.status].label}
                      </span>
                    </div>
                  </div>

                  {/* Actions */}
                  {entry.status === "confirmed" && (
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleApprove(entry.id)}
                        className="rounded-md bg-green-50 px-3 py-1.5 text-xs font-medium text-green-700 transition hover:bg-green-100"
                      >
                        ✓ Approve
                      </button>
                      <button
                        onClick={() => setRejectingId(entry.id)}
                        className="rounded-md bg-red-50 px-3 py-1.5 text-xs font-medium text-red-700 transition hover:bg-red-100"
                      >
                        ✗ Reject
                      </button>
                    </div>
                  )}
                  {entry.status === "approved" && (
                    <span className="rounded-md bg-green-50 px-2.5 py-1 text-xs font-medium text-green-600">✓ Approved</span>
                  )}
                  {entry.status === "rejected" && (
                    <span className="rounded-md bg-red-50 px-2.5 py-1 text-xs font-medium text-red-600">✗ Rejected</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Reject Modal */}
        {rejectingId && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30">
            <div className="w-96 rounded-xl border bg-white p-6 shadow-xl">
              <h3 className="text-sm font-semibold text-gray-900">Reject Entry</h3>
              <p className="mt-1 text-xs text-gray-500">Provide a reason for rejection:</p>
              <textarea
                value={rejectReason}
                onChange={(e) => setRejectReason(e.target.value)}
                className="mt-3 w-full rounded-lg border border-gray-300 p-3 text-sm focus:border-red-500 focus:outline-none"
                rows={3}
                placeholder="e.g. Hours seem too high for this task..."
                autoFocus
              />
              <div className="mt-4 flex justify-end gap-2">
                <button
                  onClick={() => { setRejectingId(null); setRejectReason(""); }}
                  className="rounded-lg px-4 py-2 text-sm text-gray-600 hover:bg-gray-100"
                >
                  Cancel
                </button>
                <button
                  onClick={() => handleReject(rejectingId)}
                  disabled={!rejectReason.trim()}
                  className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
                >
                  Confirm Reject
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
