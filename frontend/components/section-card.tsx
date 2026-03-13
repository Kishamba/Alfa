import { ReactNode } from "react";

type SectionCardProps = {
  id?: string;
  title: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
};

export function SectionCard({ id, title, subtitle, action, children }: SectionCardProps) {
  return (
    <section id={id} className="rounded-[28px] border border-ink/10 bg-white/90 p-5 shadow-card backdrop-blur md:p-6">
      <div className="mb-4 flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-ink">{title}</h2>
          {subtitle ? <p className="text-sm text-ink/65">{subtitle}</p> : null}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

