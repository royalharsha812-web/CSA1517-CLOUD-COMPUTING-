export function StatusBadge({ label, variant = "neutral" }) {
  const styles = {
    high: "bg-rose-50 text-rose-700 border-rose-200",
    medium: "bg-amber-50 text-amber-700 border-amber-200",
    low: "bg-emerald-50 text-emerald-700 border-emerald-200",
    success: "bg-emerald-50 text-emerald-700 border-emerald-200",
    info: "bg-indigo-50 text-indigo-700 border-indigo-200",
    warning: "bg-amber-50 text-amber-700 border-amber-200",
    neutral: "bg-slate-100 text-slate-700 border-slate-200",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        styles[variant] || styles.neutral
      }`}
    >
      {label}
    </span>
  );
}

export function RiskBadge({ level }) {
  if (!level) return <StatusBadge label="Unscored" variant="neutral" />;
  const key = level.toLowerCase();
  return <StatusBadge label={`${level} Risk`} variant={key} />;
}

