"use client";

/**
 * NavTabs — mobile-first bottom navigation bar.
 *
 * On mobile: fixed bottom bar with icon + label tabs.
 * On desktop: hidden (desktop users scroll the single-page dashboard).
 *
 * Each tab scrolls the page to a named section via id anchors.
 * This avoids a full route change and keeps the single-page architecture
 * while giving mobile users easy section jumping.
 */

type Tab = {
  id: string;
  label: string;
  icon: string;
};

const TABS: Tab[] = [
  { id: "section-control",      label: "Control",  icon: "⚡" },
  { id: "section-opportunities", label: "Signals",  icon: "🔍" },
  { id: "section-airdrops",     label: "Airdrop",  icon: "🪂" },
  { id: "section-ipo",          label: "IPO",      icon: "🎯" },
  { id: "section-feed",         label: "Feed",     icon: "📡" },
  { id: "section-logs",         label: "Logs",     icon: "🗂️" },
];

export function NavTabs() {
  function scrollTo(id: string) {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  return (
    <nav
      className="
        fixed bottom-0 left-0 right-0 z-50
        flex items-center justify-around
        border-t border-ink/10 bg-white/90 backdrop-blur-md
        pb-safe pt-2
        md:hidden
      "
      aria-label="Section navigation"
    >
      {TABS.map((tab) => (
        <button
          key={tab.id}
          onClick={() => scrollTo(tab.id)}
          className="
            flex flex-col items-center gap-0.5
            min-w-0 flex-1
            px-1 py-1
            text-ink/60 transition-colors
            active:text-ember
            focus:outline-none focus-visible:ring-2 focus-visible:ring-ember
          "
          aria-label={`Jump to ${tab.label}`}
        >
          <span className="text-base leading-none">{tab.icon}</span>
          <span className="truncate text-[10px] font-medium tracking-wide">{tab.label}</span>
        </button>
      ))}
    </nav>
  );
}
