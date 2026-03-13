"use client";

import { DashboardData, RuntimeEvent } from "../lib/types";
import { SectionCard } from "./section-card";

export function AlfaConsole({ dashboard }: { dashboard: DashboardData }) {
  const events = dashboard.runtime.events.slice(0, 8);

  return (
    <SectionCard title="Alfa Console" subtitle="What Alfa is doing now and what it just delegated">
      <div className="grid gap-3 sm:grid-cols-2">
        <ConsoleTile label="Current status" value={dashboard.runtime.current_status} />
        <ConsoleTile label="Current step" value={dashboard.runtime.current_step} />
        <ConsoleTile label="Run count" value={String(dashboard.supervisor.run_count)} />
        <ConsoleTile label="Last run" value={dashboard.supervisor.last_run_at ?? "No runs yet"} />
      </div>
      <div className="mt-4 space-y-3">
        {events.length === 0 ? (
          <p className="rounded-2xl bg-sand/80 p-4 text-sm text-ink/65">No Alfa events yet.</p>
        ) : (
          events.map((event, index) => <EventCard key={`${event.timestamp}-${index}`} event={event} />)
        )}
      </div>
    </SectionCard>
  );
}

function ConsoleTile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl bg-sand/80 p-4">
      <p className="text-xs uppercase tracking-[0.2em] text-ink/50">{label}</p>
      <p className="mt-2 text-sm font-semibold text-ink">{value}</p>
    </div>
  );
}

function EventCard({ event }: { event: RuntimeEvent }) {
  return (
    <div className="rounded-2xl border border-ink/10 p-3">
      <div className="flex items-center justify-between gap-3">
        <p className="font-medium text-ink">{event.agent_id ?? event.type}</p>
        <p className="text-xs uppercase tracking-[0.18em] text-ink/50">{event.timestamp}</p>
      </div>
      <p className="mt-2 text-sm text-ink/75">{event.summary ?? event.message}</p>
    </div>
  );
}

