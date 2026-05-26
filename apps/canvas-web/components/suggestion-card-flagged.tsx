"use client";

import { useState } from "react";

interface AuditFlag {
  kind: string;
  detail: string;
  suggestedOptions: string[];
}

interface FlaggedCardActionsProps {
  draftId: string;
  flags: AuditFlag[];
  onRecategorize: (draftId: string, category: string) => void;
  onKeepAsOverrun: (draftId: string) => void;
  onAskPM: (draftId: string) => void;
}

/**
 * Flagged-state UI for Suggestion Cards (Req 3.3).
 * Shows 3 resolution buttons: Re-categorize, Keep as Overrun, Ask PM.
 */
export function FlaggedCardActions({
  draftId,
  flags,
  onRecategorize,
  onKeepAsOverrun,
  onAskPM,
}: FlaggedCardActionsProps) {
  const [selectedCategory, setSelectedCategory] = useState("");

  // Get suggested categories from flags
  const suggestions = flags
    .flatMap((f) => f.suggestedOptions)
    .filter((opt) => !["Re-categorize", "Keep as Overrun", "Ask PM"].includes(opt));

  return (
    <div className="mt-3 space-y-2 rounded-md border border-amber-200 bg-amber-50 p-3">
      {/* Flag details */}
      {flags.map((flag, i) => (
        <p key={i} className="text-xs text-amber-800">
          ⚠ {flag.detail}
        </p>
      ))}

      {/* Resolution buttons */}
      <div className="flex flex-wrap gap-2 pt-2">
        {/* Re-categorize */}
        {suggestions.length > 0 && (
          <div className="flex items-center gap-1">
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="rounded border border-amber-300 bg-white px-2 py-1 text-xs"
              aria-label="Select new category"
            >
              <option value="">Select category...</option>
              {suggestions.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
            <button
              onClick={() => selectedCategory && onRecategorize(draftId, selectedCategory)}
              disabled={!selectedCategory}
              className="rounded-md bg-blue-100 px-2 py-1 text-xs font-medium text-blue-700 hover:bg-blue-200 disabled:opacity-50"
              aria-label="Re-categorize this draft"
            >
              Re-categorize
            </button>
          </div>
        )}

        {/* Keep as Overrun */}
        <button
          onClick={() => onKeepAsOverrun(draftId)}
          className="rounded-md bg-amber-100 px-2 py-1 text-xs font-medium text-amber-700 hover:bg-amber-200"
          aria-label="Keep as overrun"
        >
          Keep as Overrun
        </button>

        {/* Ask PM */}
        <button
          onClick={() => onAskPM(draftId)}
          className="rounded-md bg-purple-100 px-2 py-1 text-xs font-medium text-purple-700 hover:bg-purple-200"
          aria-label="Ask Project Manager"
        >
          Ask PM
        </button>
      </div>
    </div>
  );
}
