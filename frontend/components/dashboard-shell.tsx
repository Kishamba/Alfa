"use client";

import { useEffect, useState } from "react";

import { getDashboardBundle } from "../lib/api";
import { DashboardBundle, Opportunity } from "../lib/types";
import { AirdropReport } from "./airdrop-report";
import { NavTabs } from "./nav-tabs";
import { OpportunityActions } from "./opportunity-actions";
import { SectionCard } from "./section-card";
import { StatusPill } from "./status-pill";
import { SupervisorControls } from "./supervisor-controls";
import { IPOControls } from "./ipo-controls";

type DashboardShellProps = { initialData: DashboardBundle };

function fmtTime(iso: string | null | undefined) {
  if (!iso) return "—";
  const d = new Date(iso);
  const h = d.getHours().toString().padStart(2, "0");
  const m = d.getMinutes().toString().padStart(2, "0");
  const s = d.getSeconds().toString().padStart(2, "0");
  return `${h}:${m}:${s}`;
}

function confidenceColor(c: number) {
  if (c >= 0.7) return "bg-moss/20 text-moss";
  if (c >= 0.4) return "bg-sand/60 text-amber-700";
  return "bg-ember/15 text-ember";
}

export function DashboardShell({ initialData }: DashboardShellProps) {
  const [data, setData] = useState(initialData);
  const [isRefreshing, setIsRefreshing] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const refresh = async () => {
      setIsRefreshing(true);
      try {
        const next = await getDashboardBundle();
        if (!cancelled) setData(next);
      } finally {
        if (!cancelled) setIsRefreshing(false);
      }
    };
    const id = window.setInterval(refresh, 5000);
    return () => { cancelled = true; window.clearInterval(id); };
  }, []);

  const { dashboard, opportunities, tasks, ipoCampaigns, feed, logs, agents, orchestrator, airdrops } = data;

  const topOpps = [...opportunities]
    .sort((a, b) => b.confidence - a.confidence || b.estimated_roi - a.estimated_roi)
    .slice(0, 20);

  const needsHuman = ipoCampaigns.filter(c => c.user_action_request);
  const autoRunning = ipoCampaigns.filter(c => !c.user_action_request && c.status !== "done");


  return (
    <>
      <NavTabs />
      <main className="mx-auto flex min-h-screen w-full max-w-5xl flex-col gap-4 px-4 py-4 pb-28 md:pb-8 md:px-6 md:py-6">

        {/* ── HERO ── */}
        <section className="overflow-hidden rounded-[28px] bg-ink px-5 py-6 text-white md:px-8 md:py-8">
          <div className="flex flex-col gap-5 md:flex-row md:items-center md:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-white/50 mb-1">
                Autonomous A2A Agent
              </p>
              <h1 className="text-2xl font-bold md:text-4xl">AI Enthusiast</h1>
              <p className="mt-1 text-sm text-white/60">
                {orchestrator.enabled
                  ? `⚡ ${orchestrator.current_strategy.label} — loop #${orchestrator.total_runs}`
                  : "Supervisor mode"}
              </p>
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <Metric label="Revenue" value={`$${orchestrator.total_revenue.toFixed(2)}`} accent="text-moss" />
              <Metric label="Runs" value={String(orchestrator.total_runs)} accent="text-sand" />
              <Metric label="Found" value={String(opportunities.length)} accent="text-white" />
              <Metric label="Sync" value={isRefreshing ? "..." : "live"} accent="text-white/60" />
            </div>
          </div>
        </section>

        {/* ── CONTROL ── */}
        <section id="section-control">
          <SectionCard
            title="Control Room"
            subtitle="Alpha Hegemon — autonomous earning loop"
            action={<SupervisorControls enabled={dashboard.supervisor.enabled} />}
          >
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 mb-4">
              <Tile label="Strategy" value={orchestrator.current_strategy.label.split(" ").slice(0,2).join(" ")} />
              <Tile label="Mode" value={orchestrator.alpha_mode_active ? "Alpha" : "Steady"} />
              <Tile label="Zero runs" value={`${orchestrator.consecutive_zero_runs}/${orchestrator.max_zero_runs}`} />
              <Tile label="Pivots" value={String(orchestrator.pivot_count)} />
            </div>

            {/* Live activity */}
            <div className="rounded-2xl bg-ink/5 p-4 mb-3">
              <p className="text-xs uppercase tracking-[0.2em] text-ink/40 mb-2">Live activity</p>
              <p className="text-sm text-ink/80">
                {dashboard.runtime.events[0]?.summary ??
                  dashboard.runtime.events[0]?.message ??
                  "Waiting for next run..."}
              </p>
            </div>

            {/* Recent events - compact */}
            <div className="space-y-2">
              {dashboard.runtime.events.slice(0, 5).map((e, i) => (
                <div key={`${e.timestamp}-${i}`} className="flex items-start gap-3 rounded-xl bg-mist/30 px-3 py-2">
                  <span className="mt-0.5 shrink-0 text-xs text-ink/40 font-mono">{e.timestamp?.slice(11,19) ?? "—"}</span>
                  <div className="min-w-0">
                    <span className="text-xs font-semibold text-ink/70 mr-2">{e.agent_id ?? e.type}</span>
                    <span className="text-sm text-ink/75">{e.summary ?? e.message}</span>
                  </div>
                </div>
              ))}
            </div>

            {/* Agents status inline */}
            <div className="mt-4 flex flex-wrap gap-2">
              {agents.map(a => (
                <div key={a.agent_id} className="flex items-center gap-1.5 rounded-full border border-ink/10 px-3 py-1">
                  <span className={`h-1.5 w-1.5 rounded-full ${a.status === "running" ? "bg-moss" : a.status === "idle" ? "bg-sand" : "bg-ink/20"}`} />
                  <span className="text-xs text-ink/70">{a.name}</span>
                </div>
              ))}
            </div>
          </SectionCard>
        </section>

        {/* ── OPPORTUNITIES ── */}
        <section id="section-opportunities">
          <SectionCard
            title={`Opportunities (${topOpps.length})`}
            subtitle="Sorted by confidence · auto-executing where possible"
          >
            {topOpps.length === 0 ? (
              <Empty label="Agents are scanning... check back in a moment." />
            ) : (
              <div className="space-y-3">
                {topOpps.map(opp => <OppCard key={opp.id} opp={opp} />)}
              </div>
            )}
          </SectionCard>
        </section>

        {/* ── NEEDS HUMAN ── */}
        {needsHuman.length > 0 && (
          <section id="section-human">
            <SectionCard
              title={`Action Required (${needsHuman.length})`}
              subtitle="These need your help — Telegram notification sent"
            >
              <div className="space-y-3">
                {needsHuman.map(c => (
                  <div key={c.id} className="rounded-2xl border border-amber-300/70 bg-amber-50/80 p-4">
                    <div className="flex items-start justify-between gap-3">
                      <p className="font-semibold text-ink">{c.title}</p>
                      <span className="shrink-0 rounded-full bg-amber-200 px-2 py-0.5 text-xs font-semibold text-amber-800">
                        NEEDS YOU
                      </span>
                    </div>
                    <p className="mt-2 text-sm text-ink/80">{c.user_action_request?.blocker}</p>
                    {c.user_action_request?.url && (
                      <p className="mt-1 text-xs text-ink/50 break-all">{c.user_action_request.url}</p>
                    )}
                    <ol className="mt-3 space-y-1">
                      {c.user_action_request?.steps.map((s, i) => (
                        <li key={i} className="text-sm text-ink/75">
                          <span className="font-semibold">{i + 1}.</span> {s}
                        </li>
                      ))}
                    </ol>
                    <IPOControls taskId={c.id} status={c.status} />
                  </div>
                ))}
              </div>
            </SectionCard>
          </section>
        )}

        {/* ── IPO AUTO-RUNNING ── */}
        <section id="section-ipo">
          <SectionCard
            title={`IPO / Quest Pipeline (${ipoCampaigns.length})`}
            subtitle="Campaigns agents are executing autonomously"
          >
            {ipoCampaigns.length === 0 ? (
              <Empty label="No IPO campaigns yet." />
            ) : (
              <div className="space-y-3">
                {autoRunning.slice(0, 8).map(c => (
                  <div key={c.id} className="rounded-2xl border border-ink/10 p-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-medium text-ink truncate">{c.title}</p>
                        <p className="text-xs text-ink/50 mt-0.5">{c.reward_model}</p>
                      </div>
                      <StatusPill value={c.status} />
                    </div>
                    <p className="mt-2 text-sm text-ink/70 line-clamp-2">{c.goal}</p>
                    {c.browser_run && (
                      <p className="mt-2 text-xs text-ink/50">
                        Browser: {c.browser_run.runner_status} · {c.browser_run.page_title?.slice(0, 50) ?? "—"}
                      </p>
                    )}
                  </div>
                ))}
                {ipoCampaigns.length > 8 && (
                  <p className="text-center text-xs text-ink/40">+{ipoCampaigns.length - 8} more campaigns running</p>
                )}
              </div>
            )}
          </SectionCard>
        </section>

        {/* ── AIRDROPS ── */}
        <section id="section-airdrops">
          <SectionCard
            title={`Airdrop Farming (${airdrops.total})`}
            subtitle="Поиск → регистрация → таски → харвест. Агент помнит всё."
          >
            <AirdropReport snapshot={airdrops} />
          </SectionCard>
        </section>

        {/* ── TASKS ── */}
        <section id="section-tasks">
          <SectionCard title={`Tasks (${tasks.length})`} subtitle="Executed work by agents">
            {tasks.length === 0 ? (
              <Empty label="No tasks executed yet." />
            ) : (
              <div className="space-y-2">
                {tasks.slice(0, 10).map(t => (
                  <div key={t.id} className="flex items-center gap-3 rounded-xl bg-mist/30 px-3 py-2">
                    <div className="min-w-0 flex-1">
                      <span className="text-sm font-medium text-ink mr-2">{t.task_type}</span>
                      <span className="text-sm text-ink/60 line-clamp-1">
                        {String(t.result?.summary ?? "Completed")}
                      </span>
                    </div>
                    <StatusPill value={t.status} />
                  </div>
                ))}
              </div>
            )}
          </SectionCard>
        </section>

        {/* ── FEED ── */}
        <section id="section-feed">
          <SectionCard title="Telegram Feed" subtitle="Published AI signals and reports">
            {feed.length === 0 ? (
              <Empty label="No posts published yet." />
            ) : (
              <div className="space-y-3">
                {feed.slice(0, 5).map(entry => (
                  <div key={entry.id} className="rounded-2xl bg-ink p-4 text-white">
                    <p className="text-sm leading-relaxed text-white/85 whitespace-pre-wrap">{entry.message}</p>
                  </div>
                ))}
              </div>
            )}
          </SectionCard>
        </section>

        {/* ── LOGS ── */}
        <section id="section-logs">
          <SectionCard title="Logs" subtitle="Agent action trace">
            {logs.length === 0 ? (
              <Empty label="No logs yet." />
            ) : (
              <div className="space-y-1.5">
                {logs.slice(0, 15).map(log => (
                  <div key={log.id} className="flex items-start gap-3 rounded-xl border border-ink/8 px-3 py-2">
                    <span className="shrink-0 text-xs font-mono text-ink/35 mt-0.5" suppressHydrationWarning>
                      {fmtTime(log.created_at)}
                    </span>
                    <div className="min-w-0 flex-1">
                      <span className="text-xs font-semibold text-ink/60 mr-2 uppercase">{log.action_type}</span>
                      <span className="text-sm text-ink/75">{log.message}</span>
                    </div>
                    <StatusPill value={log.status} />
                  </div>
                ))}
              </div>
            )}
          </SectionCard>
        </section>

      </main>
    </>
  );
}

/* ── SUB-COMPONENTS ── */

function OppCard({ opp }: { opp: Opportunity }) {
  const pct = Math.round(opp.confidence * 100);
  return (
    <div className="rounded-2xl border border-ink/10 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-semibold text-ink leading-snug">{opp.title}</p>
          <p className="text-xs text-ink/45 mt-0.5">{opp.source} · {opp.platform}</p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${confidenceColor(opp.confidence)}`}>
            {pct}%
          </span>
          <StatusPill value={opp.status} />
        </div>
      </div>
      <p className="mt-2 text-sm text-ink/70 line-clamp-2">{opp.idea}</p>
      <div className="mt-3 flex items-center gap-4 text-xs text-ink/45">
        <span>ROI {opp.estimated_roi.toFixed(1)}x</span>
        <span>{opp.difficulty}</span>
      </div>
      <OpportunityActions opportunityId={opp.id} />
    </div>
  );
}

function Metric({ label, value, accent }: { label: string; value: string; accent: string }) {
  return (
    <div className="rounded-2xl bg-white/10 px-4 py-3 backdrop-blur">
      <p className="text-xs uppercase tracking-[0.2em] text-white/45">{label}</p>
      <p className={`mt-1 text-xl font-bold ${accent}`}>{value}</p>
    </div>
  );
}

function Tile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl bg-sand/70 p-3">
      <p className="text-xs uppercase tracking-[0.18em] text-ink/45">{label}</p>
      <p className="mt-1 text-sm font-semibold text-ink">{value}</p>
    </div>
  );
}

function Empty({ label }: { label: string }) {
  return <p className="rounded-2xl bg-sand/50 p-4 text-sm text-ink/55">{label}</p>;
}

