"use client";

interface GreetingStateProps {
  draftCount: number;
  userName?: string;
}

export function GreetingState({ draftCount, userName }: GreetingStateProps) {
  const greeting = getTimeGreeting();

  return (
    <div className="rounded-lg bg-gradient-to-r from-blue-50 to-indigo-50 p-5">
      <h2 className="text-base font-semibold text-gray-800">
        {greeting}{userName ? `, ${userName}` : ""} 👋
      </h2>
      <p className="mt-1 text-sm text-gray-600">
        {draftCount > 0
          ? `AI เตรียม ${draftCount} timesheet draft จาก Calendar ของคุณแล้ว — ตรวจสอบแล้วกด Confirm ได้เลย`
          : "ยังไม่มี events วันนี้ — ลองเพิ่ม event ใน Calendar แล้วกด Refresh"}
      </p>
    </div>
  );
}

function getTimeGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "สวัสดีตอนเช้า";
  if (hour < 17) return "สวัสดีตอนบ่าย";
  return "สวัสดีตอนเย็น";
}
