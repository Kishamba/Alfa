type StatusPillProps = {
  value: string;
};

const colorMap: Record<string, string> = {
  running: "bg-moss/15 text-moss",
  completed: "bg-moss/15 text-moss",
  active: "bg-moss/15 text-moss",
  queued: "bg-ember/15 text-ember",
  selected: "bg-ember/15 text-ember",
  approved: "bg-ink/10 text-ink",
  rejected: "bg-red-100 text-red-600"
};

export function StatusPill({ value }: StatusPillProps) {
  return (
    <span
      className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] ${
        colorMap[value] ?? "bg-ink/10 text-ink"
      }`}
    >
      {value}
    </span>
  );
}

