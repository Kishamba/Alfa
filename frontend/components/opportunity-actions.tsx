"use client";

import { useTransition } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

export function OpportunityActions({ opportunityId }: { opportunityId: number }) {
  const [isPending, startTransition] = useTransition();

  const submit = (action: "approve" | "reject") => {
    startTransition(async () => {
      await fetch(`${API_BASE}/opportunities/${opportunityId}/${action}`, {
        method: "POST"
      });
      window.location.reload();
    });
  };

  return (
    <div className="mt-3 flex gap-2">
      <button
        className="rounded-full bg-ink px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"
        disabled={isPending}
        onClick={() => submit("approve")}
      >
        Approve experiment
      </button>
      <button
        className="rounded-full border border-ink/15 px-3 py-2 text-xs font-semibold text-ink disabled:opacity-50"
        disabled={isPending}
        onClick={() => submit("reject")}
      >
        Reject opportunity
      </button>
    </div>
  );
}

