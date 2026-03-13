"use client";

import { useTransition } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export function IPOControls({ taskId, status }: { taskId: number; status: string }) {
  const [isPending, startTransition] = useTransition();

  const submit = (path: string, body?: Record<string, unknown>) => {
    startTransition(async () => {
      await fetch(`${API_BASE}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: body ? JSON.stringify(body) : undefined
      });
      window.location.reload();
    });
  };

  return (
    <div className="mt-3 flex gap-2">
      <button
        className="rounded-full bg-ink px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"
        disabled={isPending || status !== "planned"}
        onClick={() => submit(`/ipo-campaigns/${taskId}/start`)}
      >
        Start
      </button>
      <button
        className="rounded-full border border-ink/15 px-3 py-2 text-xs font-semibold text-ink disabled:opacity-50"
        disabled={isPending || (status !== "planned" && status !== "in_progress")}
        onClick={() => submit(`/ipo-campaigns/${taskId}/run-browser`)}
      >
        Browser run
      </button>
      <button
        className="rounded-full border border-ink/15 px-3 py-2 text-xs font-semibold text-ink disabled:opacity-50"
        disabled={isPending || status !== "in_progress"}
        onClick={() =>
          submit(`/ipo-campaigns/${taskId}/submit`, {
            proof_items_collected: ["manual-proof-link", "wallet-proof"],
            reward_notes: "Submitted from dashboard"
          })
        }
      >
        Submit
      </button>
      <button
        className="rounded-full border border-moss/20 bg-moss/10 px-3 py-2 text-xs font-semibold text-moss disabled:opacity-50"
        disabled={isPending || status !== "submitted"}
        onClick={() =>
          submit(`/ipo-campaigns/${taskId}/reward`, {
            amount: 1,
            source: "ipo_campaign",
            reward_notes: "Reward confirmed from dashboard"
          })
        }
      >
        Rewarded
      </button>
    </div>
  );
}
