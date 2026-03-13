"use client";

import { useState } from "react";
import { huntAndFarmAirdrops } from "../lib/api";
import { AirdropCampaign, AirdropSnapshot } from "../lib/types";

const TIER_COLOR: Record<string, string> = {
  gem:  "border-purple-300 bg-purple-50/80",
  high: "border-moss/40 bg-green-50/60",
  mid:  "border-sand bg-amber-50/50",
  low:  "border-ink/10 bg-white/70",
};
const TIER_BADGE: Record<string, string> = {
  gem:  "bg-purple-100 text-purple-700",
  high: "bg-moss/20 text-moss",
  mid:  "bg-sand text-amber-700",
  low:  "bg-ink/10 text-ink/50",
};
const STATUS_COLOR: Record<string, string> = {
  discovered:    "bg-ink/10 text-ink/50",
  registered:    "bg-sky-100 text-sky-700",
  farming:       "bg-moss/20 text-moss",
  harvest_ready: "bg-amber-100 text-amber-700",
  harvested:     "bg-emerald-100 text-emerald-700",
  expired:       "bg-red-100 text-red-500",
  failed:        "bg-red-100 text-red-500",
};
const STATUS_LABEL: Record<string, string> = {
  discovered:    "Найден",
  registered:    "Зарег.",
  farming:       "Фармим",
  harvest_ready: "Собирать!",
  harvested:     "Собран",
  expired:       "Истёк",
  failed:        "Ошибка",
};

type Props = { snapshot: AirdropSnapshot };

export function AirdropReport({ snapshot }: Props) {
  const [filter, setFilter] = useState<string>("all");
  const [loading, setLoading] = useState(false);

  const filtered = snapshot.campaigns.filter(c => {
    if (filter === "all") return true;
    if (filter === "gem") return c.tier === "gem";
    if (filter === "ready") return c.status === "harvest_ready";
    if (filter === "active") return ["registered", "farming"].includes(c.status);
    return c.status === filter;
  });

  const sorted = [...filtered].sort((a, b) => {
    const tierOrder = ["gem", "high", "mid", "low"];
    const tA = tierOrder.indexOf(a.tier);
    const tB = tierOrder.indexOf(b.tier);
    if (tA !== tB) return tA - tB;
    return b.confidence - a.confidence;
  });

  const totalExpected = snapshot.campaigns.reduce(
    (s, c) => s + c.harvest_amount_expected, 0
  );
  const totalReceived = snapshot.campaigns.reduce(
    (s, c) => s + c.harvest_amount_received, 0
  );

  async function handleHunt() {
    setLoading(true);
    try { await huntAndFarmAirdrops(); } finally { setLoading(false); }
  }

  return (
    <div className="space-y-4">
      {/* Summary stats */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatBox label="Всего кампаний" value={snapshot.total} sub="отслеживается" color="text-ink" />
        <StatBox label="Фармим" value={snapshot.farming} sub="активных" color="text-moss" />
        <StatBox label="Готово собирать" value={snapshot.harvest_ready} sub="ждут клейма" color="text-amber-600" />
        <StatBox label="Уже собрано" value={snapshot.harvested} sub="успешно" color="text-emerald-600" />
      </div>

      {/* Token summary */}
      <div className="rounded-2xl bg-ink p-4 text-white">
        <p className="text-xs uppercase tracking-widest text-white/40 mb-2">Урожай</p>
        <div className="flex items-end justify-between">
          <div>
            <p className="text-2xl font-bold text-moss">{totalReceived.toFixed(0)} <span className="text-sm font-normal text-white/50">получено токенов</span></p>
            <p className="mt-1 text-sm text-white/50">Ожидается ещё: <span className="text-white/80">{totalExpected.toFixed(0)} токенов</span></p>
          </div>
          <button
            onClick={handleHunt}
            disabled={loading}
            className="rounded-full bg-white/10 px-4 py-2 text-sm font-semibold text-white transition hover:bg-white/20 disabled:opacity-50"
          >
            {loading ? "Ищем..." : "Hunt + Farm"}
          </button>
        </div>
      </div>

      {/* Filter pills */}
      <div className="flex flex-wrap gap-2">
        {[
          { key: "all",    label: `Все (${snapshot.total})` },
          { key: "gem",    label: `Gem (${snapshot.campaigns.filter(c => c.tier === "gem").length})` },
          { key: "ready",  label: `Harvest (${snapshot.harvest_ready})` },
          { key: "active", label: `Активные (${snapshot.farming})` },
          { key: "harvested", label: `Собранные (${snapshot.harvested})` },
        ].map(f => (
          <button
            key={f.key}
            onClick={() => setFilter(f.key)}
            className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
              filter === f.key
                ? "bg-ink text-white"
                : "bg-sand/70 text-ink/60 hover:bg-sand"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Campaign list */}
      {sorted.length === 0 ? (
        <p className="rounded-2xl bg-sand/50 p-4 text-sm text-ink/55">
          Нажми Hunt + Farm — агент найдёт и зарегистрируется на airdrops.
        </p>
      ) : (
        <div className="space-y-2">
          {sorted.map(c => <CampaignRow key={c.id} campaign={c} />)}
        </div>
      )}
    </div>
  );
}

function CampaignRow({ campaign: c }: { campaign: AirdropCampaign }) {
  const [open, setOpen] = useState(false);
  const pct = c.tasks_total > 0 ? Math.round((c.tasks_done / c.tasks_total) * 100) : 0;
  const isReady = c.status === "harvest_ready";

  return (
    <div
      className={`rounded-2xl border p-3 transition ${TIER_COLOR[c.tier] ?? TIER_COLOR.low} ${isReady ? "ring-1 ring-amber-400" : ""}`}
    >
      {/* Header row */}
      <button
        onClick={() => setOpen(v => !v)}
        className="flex w-full items-start justify-between gap-2 text-left"
      >
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${TIER_BADGE[c.tier] ?? TIER_BADGE.low}`}>
              {c.tier.toUpperCase()}
            </span>
            <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${STATUS_COLOR[c.status] ?? "bg-ink/10 text-ink/50"}`}>
              {STATUS_LABEL[c.status] ?? c.status}
            </span>
            {c.harvest_token && (
              <span className="text-xs font-bold text-ink/60">{c.harvest_token}</span>
            )}
          </div>
          <p className="mt-1 truncate font-semibold text-ink">{c.name}</p>
          <p className="text-xs text-ink/45">{c.platform} · {c.project_name}</p>
        </div>
        <span className="shrink-0 text-xs text-ink/30 mt-1">{open ? "▲" : "▼"}</span>
      </button>

      {/* Progress bar */}
      {c.tasks_total > 0 && (
        <div className="mt-3">
          <div className="flex justify-between text-xs text-ink/40 mb-1">
            <span>Таски: {c.tasks_done}/{c.tasks_total}</span>
            <span>{pct}%</span>
          </div>
          <div className="h-2 w-full rounded-full bg-ink/10">
            <div
              className={`h-2 rounded-full transition-all ${isReady ? "bg-amber-400" : "bg-moss"}`}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      )}

      {/* Expanded detail */}
      {open && (
        <div className="mt-3 space-y-2 border-t border-ink/8 pt-3">
          {/* Tasks list */}
          {c.tasks_json.length > 0 && (
            <div className="space-y-1">
              {c.tasks_json.map(task => (
                <div key={task.id} className="flex items-center gap-2 text-sm">
                  <span className={`shrink-0 text-base ${task.done ? "text-moss" : "text-ink/25"}`}>
                    {task.done ? "✓" : "○"}
                  </span>
                  <span className={task.done ? "text-ink/60 line-through" : "text-ink/80"}>{task.name}</span>
                  <span className="ml-auto shrink-0 rounded-full bg-ink/8 px-2 py-0.5 text-xs text-ink/40">
                    {task.type}
                  </span>
                </div>
              ))}
            </div>
          )}

          {/* Meta */}
          <div className="mt-2 flex flex-wrap gap-3 text-xs text-ink/45">
            <span>Кошелёк: {c.wallet_address ? `${c.wallet_address.slice(0, 8)}…` : "не задан"}</span>
            {c.harvest_amount_expected > 0 && (
              <span>Ожидается: {c.harvest_amount_expected} {c.harvest_token}</span>
            )}
            {c.harvest_amount_received > 0 && (
              <span className="text-emerald-600 font-semibold">Получено: {c.harvest_amount_received} {c.harvest_token}</span>
            )}
            {c.last_checked_at && (
              <span>Проверено: {c.last_checked_at.slice(11, 19)}</span>
            )}
          </div>

          {/* Tags */}
          {c.tags.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-1">
              {c.tags.map(tag => (
                <span key={tag} className="rounded-full bg-ink/8 px-2 py-0.5 text-xs text-ink/40">{tag}</span>
              ))}
            </div>
          )}

          {/* CTA for harvest_ready */}
          {isReady && (
            <div className="mt-2 rounded-xl bg-amber-100 p-3">
              <p className="text-xs font-semibold text-amber-800">
                Все таски выполнены! Зайди на {c.campaign_url} и нажми Claim.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function StatBox({ label, value, sub, color }: { label: string; value: number; sub: string; color: string }) {
  return (
    <div className="rounded-2xl bg-sand/60 p-4">
      <p className={`text-3xl font-bold ${color}`}>{value}</p>
      <p className="text-xs font-semibold text-ink mt-1">{label}</p>
      <p className="text-xs text-ink/40">{sub}</p>
    </div>
  );
}
