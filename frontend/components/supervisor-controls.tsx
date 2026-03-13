"use client";

import { useTransition } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export function SupervisorControls({ enabled }: { enabled: boolean }) {
  const [isPending, startTransition] = useTransition();

  const submit = (path: string) => {
    startTransition(async () => {
      await fetch(`${API_BASE}${path}`, { method: "POST" });
      window.location.reload();
    });
  };

  return (
    <div className="flex gap-2">
      <button
        className="rounded-full bg-ink px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"
        disabled={isPending || enabled}
        onClick={() => submit("/supervisor/start")}
      >
        Start loop
      </button>
      <button
        className="rounded-full border border-ink/15 px-3 py-2 text-xs font-semibold text-ink disabled:opacity-50"
        disabled={isPending || !enabled}
        onClick={() => submit("/supervisor/stop")}
      >
        Stop loop
      </button>
      <button
        className="rounded-full border border-ink/15 px-3 py-2 text-xs font-semibold text-ink disabled:opacity-50"
        disabled={isPending}
        onClick={() => submit("/agent/run-local")}
      >
        Run once
      </button>
    </div>
  );
}

