"use client";

interface AISummaryProps {
  totalHours: number;
  projectCount: number;
  topProject?: string;
  topProjectPercent?: number;
}

export function AISummary({ totalHours, projectCount, topProject, topProjectPercent }: AISummaryProps) {
  if (totalHours === 0) return null;

  return (
    <div className="rounded-lg border border-blue-100 bg-blue-50 p-4">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-blue-700">
        📊 สรุปวันนี้
      </h3>
      <p className="mt-1 text-sm text-blue-900">
        คุณมี <strong>{totalHours.toFixed(1)} ชั่วโมง</strong> ใน{" "}
        <strong>{projectCount} โปรเจกต์</strong>
        {topProject && topProjectPercent
          ? ` — ${topProjectPercent}% อยู่ใน ${topProject}`
          : ""}
      </p>
    </div>
  );
}
