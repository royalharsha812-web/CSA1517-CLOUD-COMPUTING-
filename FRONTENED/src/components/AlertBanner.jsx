import { AlertCircle, CheckCircle2, Info, AlertTriangle } from "lucide-react";

export function AlertBanner({ type = "info", title, message, className = "" }) {
  const cfg = {
    info: {
      wrap: "bg-indigo-50/70 border-indigo-200 text-indigo-900",
      icon: Info,
      iconColor: "text-indigo-600",
    },
    success: {
      wrap: "bg-emerald-50/80 border-emerald-200 text-emerald-900",
      icon: CheckCircle2,
      iconColor: "text-emerald-600",
    },
    warning: {
      wrap: "bg-amber-50/80 border-amber-200 text-amber-900",
      icon: AlertTriangle,
      iconColor: "text-amber-600",
    },
    error: {
      wrap: "bg-rose-50/80 border-rose-200 text-rose-900",
      icon: AlertCircle,
      iconColor: "text-rose-600",
    },
  }[type] || {
    wrap: "bg-slate-50 border-slate-200 text-slate-900",
    icon: Info,
    iconColor: "text-slate-600",
  };

  const Icon = cfg.icon;
  return (
    <div className={`rounded-lg border p-3.5 flex items-start gap-3 text-sm ${cfg.wrap} ${className}`}>
      <Icon className={`w-4 h-4 mt-0.5 shrink-0 ${cfg.iconColor}`} />
      <div className="min-w-0">
        {title && <p className="font-semibold">{title}</p>}
        {message && <p className="text-xs sm:text-sm opacity-90 mt-0.5">{message}</p>}
      </div>
    </div>
  );
}

export function LoadingState({ label = "Loading analytics data..." }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-10 flex flex-col items-center justify-center text-slate-500">
      <div className="w-7 h-7 border-2 border-indigo-600 border-t-transparent rounded-full animate-spin mb-3" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

