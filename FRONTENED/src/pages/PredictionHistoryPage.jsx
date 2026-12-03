import { useEffect, useState } from "react";
import { Download, Eye } from "lucide-react";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { RiskBadge, StatusBadge } from "../components/StatusBadge";
import { api, extractErrorMessage } from "../services/api";
import { formatDateTime } from "../utils/formatters";

export function PredictionHistoryPage() {
  const [runs, setRuns] = useState([]);
  const [selectedDetail, setSelectedDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const list = await api.getPredictionHistory(50);
        if (!cancelled) {
          setRuns(list);
          if (list.length > 0) {
            inspectRun(list[0].id);
          }
        }
      } catch (err) {
        if (!cancelled) setError(extractErrorMessage(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const inspectRun = async (runId) => {
    setLoadingDetail(true);
    try {
      const detail = await api.getPredictionRun(runId);
      setSelectedDetail(detail);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoadingDetail(false);
    }
  };

  if (loading) return <LoadingState label="Loading prediction history..." />;
  if (error) return <AlertBanner type="error" message={error} />;

  return (
    <div className="space-y-5">
      {runs.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-sm text-slate-500">
          No prediction runs recorded yet. Run a single or batch prediction on the Churn Prediction page.
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-5 gap-5">
          {/* Runs Table */}
          <div className="xl:col-span-2 bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className="p-4 border-b border-slate-200">
              <h2 className="text-sm font-semibold text-slate-900">Prediction Runs ({runs.length})</h2>
              <p className="text-xs text-slate-500">Select a run to inspect predictions or export CSV</p>
            </div>
            <div className="divide-y divide-slate-100 max-h-[540px] overflow-y-auto">
              {runs.map((run) => {
                const active = selectedDetail?.run?.id === run.id;
                return (
                  <div
                    key={run.id}
                    onClick={() => inspectRun(run.id)}
                    className={`p-4 cursor-pointer transition-colors ${
                      active ? "bg-indigo-50/60" : "hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-medium text-slate-900">{run.model_name}</p>
                        <p className="text-xs text-slate-500 mt-0.5">
                          {run.model_version} • {run.run_type} • {formatDateTime(run.created_at)}
                        </p>
                      </div>
                      <StatusBadge label={`${run.total_processed} rows`} variant="info" />
                    </div>
                    <div className="mt-2 flex items-center gap-3 text-xs">
                      <span className="text-rose-600 font-medium">High: {run.high_risk_count}</span>
                      <span className="text-amber-600 font-medium">Med: {run.medium_risk_count}</span>
                      <span className="text-emerald-600 font-medium">Low: {run.low_risk_count}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Selected Run Details */}
          <div className="xl:col-span-3 bg-white rounded-xl border border-slate-200 p-5">
            {loadingDetail ? (
              <LoadingState label="Loading run records..." />
            ) : !selectedDetail ? (
              <div className="py-12 text-center text-xs text-slate-500 flex flex-col items-center gap-2">
                <Eye className="w-5 h-5 text-slate-400" />
                <span>Select a prediction run to inspect individual scores.</span>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-200">
                  <div>
                    <h3 className="text-sm font-semibold text-slate-900">
                      Run {selectedDetail.run.id} — {selectedDetail.run.model_name} ({selectedDetail.run.model_version})
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Avg Estimated Probability: {(selectedDetail.run.avg_probability * 100).toFixed(1)}%
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => api.downloadPredictionCsv(selectedDetail.run.id).catch((err) => setError(extractErrorMessage(err)))}
                    className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-600 text-white text-xs font-medium hover:bg-indigo-700 cursor-pointer"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Export CSV
                  </button>
                </div>

                <div className="overflow-x-auto max-h-[430px]">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                      <tr>
                        <th className="py-2.5 px-3">Customer</th>
                        <th className="py-2.5 px-3">Est. Prob</th>
                        <th className="py-2.5 px-3">Risk</th>
                        <th className="py-2.5 px-3">Top Factor</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {selectedDetail.predictions.map((p) => (
                        <tr key={p.id}>
                          <td className="py-2.5 px-3 font-medium text-slate-900">{p.customer_label}</td>
                          <td className="py-2.5 px-3 font-semibold">{p.churn_probability_pct}%</td>
                          <td className="py-2.5 px-3">
                            <RiskBadge level={p.risk_level} />
                          </td>
                          <td className="py-2.5 px-3 text-slate-600">
                            {p.top_factors?.[0]?.description || "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

