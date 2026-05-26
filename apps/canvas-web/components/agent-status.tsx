"use client";

import { useUIStore } from "@/lib/stores/ui-store";

/**
 * Agent status indicator — soft animated transition (Req 5.7).
 * Shows "Thinking", "Auditing", "Drafting" instead of a blocking spinner.
 */
export function AgentStatus() {
  const agentStatus = useUIStore((s) => s.agentStatus);

  if (agentStatus === "idle" || agentStatus === "done") return null;

  const statusLabels = {
    thinking: "Thinking",
    auditing: "Auditing",
    drafting: "Drafting",
  } as const;

  const label = statusLabels[agentStatus as keyof typeof statusLabels] ?? "Processing";

  return (
    <div
      className="flex items-center gap-2 rounded-lg bg-gray-100 px-4 py-2"
      role="status"
      aria-live="polite"
      aria-label={`AI is ${label.toLowerCase()}`}
    >
      {/* Animated dots */}
      <div className="flex gap-1">
        <span className="h-2 w-2 animate-bounce rounded-full bg-blue-500 [animation-delay:0ms]" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-blue-500 [animation-delay:150ms]" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-blue-500 [animation-delay:300ms]" />
      </div>
      <span className="text-sm text-gray-600">{label}...</span>
    </div>
  );
}
