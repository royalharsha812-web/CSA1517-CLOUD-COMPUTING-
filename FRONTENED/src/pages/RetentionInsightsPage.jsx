import { useEffect, useState } from "react";
import { Lightbulb } from "lucide-react";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";

export function RetentionInsightsPage() {
  const { activeDatasetId, loadDemoData, demoLoading } = useAppContext();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const res = await api.getRetentionInsights(activeDatasetId);
        if (!cancelled) setData(res);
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
  }, [activeDatasetId]);

  if (loading) return <LoadingState label="Evaluating rule-based retention playbooks..." />;
  if (error) return <AlertBanner type="error" message={error} />;
  if (!data || !data.has_data) {
    return (
      <EmptyState
        title="No customer data for retention insights"
        description="Upload a customer dataset or load the demo dataset to generate rule-based retention recommendations."
        onLoadDemo={loadDemoData}
        demoLoading={demoLoading}
      />
    );
  }

  return (
    <div className="space-y-5">
      <AlertBanner
        type="info"
        title="Rule-Based Heuristics vs. Machine Learning"
        message={data.disclaimer}
      />

      {data.insights.length === 0 ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-600">
          No heuristic retention flags were triggered for the current dataset attributes.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {data.insights.map((item) => (
            <div key={item.id} className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col justify-between space-y-4">
              <div className="space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div className="p-2 rounded-lg bg-indigo-50 text-indigo-600">
                      <Lightbulb className="w-4 h-4" />
                    </div>
                    <div>
                      <h2 className="text-sm font-semibold text-slate-900">{item.rule_name}</h2>
                      <p className="text-xs text-slate-500">{item.category} • {item.source_type}</p>
                    </div>
                  </div>
                  <StatusBadge
                    label={`${item.priority} Priority`}
                    variant={item.priority === "High" ? "high" : item.priority === "Medium" ? "medium" : "low"}
                  />
                </div>

                <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1">
                  <p className="font-medium text-slate-800">Observation ({item.affected_customer_count} affected)</p>
                  <p className="text-slate-600">{item.observation}</p>
                </div>

                <div className="text-xs text-slate-700">
                  <span className="font-semibold text-slate-900">Recommended Action: </span>
                  {item.recommended_action}
                </div>
              </div>

              {item.sample_customers?.length > 0 && (
                <div className="pt-3 border-t border-slate-100">
                  <p className="text-[11px] font-medium text-slate-500 uppercase mb-1.5">Sample Affected Customers</p>
                  <div className="flex flex-wrap gap-1.5">
                    {item.sample_customers.map((c) => (
                      <span
                        key={c.id}
                        className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 text-xs"
                      >
                        {c.name}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

