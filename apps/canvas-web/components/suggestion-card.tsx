"use client";

import { useState } from "react";

interface Draft {
  id: string;
  projectName: string;
  activityDate: string;
  durationMinutes: number;
  description: string;
  auditStatus: "pending" | "clean" | "flagged";
  auditFlags?: Array<{ kind: string; detail: string; suggestedOptions: string[] }>;
  status: "pending_review" | "confirmed" | "discarded";
}

interface SuggestionCardProps {
  draft: Draft;
  onConfirm: (draftId: string) => void;
  onEdit: (draftId: string) => void;
  onDiscard: (draftId: string) => void;
}

export function SuggestionCard({ draft, onConfirm, onEdit, onDiscard }: SuggestionCardProps) {
  const [isConfirming, setIsConfirming] = useState(false);

  const handleConfirm = async () => {
    setIsConfirming(true);
    onConfirm(draft.id);
    // Optimistic update — ≤500ms feedback (Req 5.4)
  };

  const statusColors = {
    pending_review: "border-blue-200 bg-white",
    confirmed: "border-green-200 bg-green-50",
    discarded: "border-gray-200 bg-gray-50 opacity-60",
  };

  const auditBadge = {
    pending: null,
    clean: <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-700">✓ Clean</span>,
    flagged: <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs text-amber-700">⚠ Flagged</span>,
  };

  const formatDuration = (minutes: number) => {
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    return h > 0 ? `${h}h ${m > 0 ? `${m}m` : ""}` : `${m}m`;
  };

  return (
    <div
      className={`rounded-lg border p-4 shadow-sm transition-all ${statusColors[draft.status]}`}
      role="article"
      aria-label={`Timesheet draft: ${draft.description}`}
    >
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-gray-900">{draft.projectName}</span>
          {auditBadge[draft.auditStatus]}
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-500">
          <span>{draft.activityDate}</span>
          <span className="font-medium">{formatDuration(draft.durationMinutes)}</span>
        </div>
      </div>

      {/* Description */}
      <p className="mt-2 text-sm text-gray-700">{draft.description}</p>

      {/* Audit Flags */}
      {draft.auditStatus === "flagged" && draft.auditFlags && (
        <div className="mt-2 rounded bg-amber-50 p-2">
          {draft.auditFlags.map((flag, i) => (
            <p key={i} className="text-xs text-amber-800">
              ⚠ {flag.detail}
            </p>
          ))}
        </div>
      )}

      {/* Actions */}
      {draft.status === "pending_review" && (
        <div className="mt-3 flex gap-2">
          <button
            onClick={handleConfirm}
            disabled={isConfirming}
            className="rounded-md bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            aria-label="Confirm this draft"
          >
            {isConfirming ? "Confirming..." : "Confirm"}
          </button>
          <button
            onClick={() => onEdit(draft.id)}
            className="rounded-md border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            aria-label="Edit this draft"
          >
            Edit
          </button>
          <button
            onClick={() => onDiscard(draft.id)}
            className="rounded-md px-3 py-1.5 text-xs font-medium text-gray-500 hover:text-red-600"
            aria-label="Discard this draft"
          >
            Discard
          </button>
        </div>
      )}

      {/* Confirmed state */}
      {draft.status === "confirmed" && (
        <div className="mt-3">
          <span className="text-xs font-medium text-green-700">✓ Confirmed — awaiting PM approval</span>
        </div>
      )}
    </div>
  );
}
