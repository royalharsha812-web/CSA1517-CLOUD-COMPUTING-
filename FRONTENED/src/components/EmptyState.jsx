import { Database, UploadCloud } from "lucide-react";
import { Link } from "react-router-dom";

export function EmptyState({
  title = "No dataset loaded yet",
  description = "Upload a customer CSV dataset or load the clearly labelled sample dataset to unlock analytics and churn predictions.",
  onLoadDemo,
  demoLoading = false,
  showUploadCta = true,
}) {
  return (
    <div className="bg-white border border-dashed border-slate-300 rounded-xl p-10 text-center max-w-2xl mx-auto my-6">
      <div className="w-12 h-12 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto mb-4">
        <Database className="w-6 h-6" />
      </div>
      <h3 className="text-base font-semibold text-slate-900">{title}</h3>
      <p className="mt-2 text-sm text-slate-600 leading-relaxed">{description}</p>
      <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
        {showUploadCta && (
          <Link
            to="/upload"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 transition-colors"
          >
            <UploadCloud className="w-4 h-4" />
            Upload CSV Dataset
          </Link>
        )}
        {onLoadDemo && (
          <button
            type="button"
            onClick={onLoadDemo}
            disabled={demoLoading}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-white border border-slate-300 text-slate-700 text-sm font-medium hover:bg-slate-50 disabled:opacity-60 transition-colors cursor-pointer"
          >
            {demoLoading ? "Loading Demo Dataset..." : "Load Demo Dataset (180 Sample Rows)"}
          </button>
        )}
      </div>
    </div>
  );
}

