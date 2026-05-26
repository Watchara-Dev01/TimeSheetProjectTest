"use client";

import { useState } from "react";

interface PrivacyToggleProps {
  initialValue?: boolean;
  onToggle?: (enabled: boolean) => void;
}

/**
 * Privacy Mode toggle — accessible from Library zone (Req 5.10).
 * Default ON (Req 5.11). Persists per user across sessions.
 */
export function PrivacyToggle({ initialValue = true, onToggle }: PrivacyToggleProps) {
  const [enabled, setEnabled] = useState(initialValue);

  const handleToggle = () => {
    const newValue = !enabled;
    setEnabled(newValue);
    onToggle?.(newValue);
    // TODO: PATCH /v1/me/privacy-mode
  };

  return (
    <div className="flex items-center justify-between px-3 py-2">
      <div>
        <span className="text-sm font-medium text-gray-700">Privacy Mode</span>
        <p className="text-xs text-gray-500">
          {enabled ? "Private events excluded" : "All events included"}
        </p>
      </div>
      <button
        role="switch"
        aria-checked={enabled}
        aria-label="Toggle Privacy Mode"
        onClick={handleToggle}
        className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
          enabled ? "bg-blue-600" : "bg-gray-300"
        }`}
      >
        <span
          className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
            enabled ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}
