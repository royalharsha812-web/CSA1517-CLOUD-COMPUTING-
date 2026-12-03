import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { StatCard } from "../components/StatCard";
import { RiskBadge } from "../components/StatusBadge";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";
import { formatCurrency } from "../utils/formatters";
import { ShieldAlert, ShieldCheck, ShieldQuestion } from "lucide-react";

export function RiskAnalysisPage() {
  const { activeDatasetId, loadDemoData, demoLoading } = useAppContext();
  const [summary, setSummary] = useState(null);
  const [customers, setCustomers] = useState([]);
  const [riskFilter, setRiskFilter] = useState("High");
  const [segmentFilter, setSegmentFilter] = useState("");
  const [sortOrder, setSortOrder] = useState("desc");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadRisk = useCallback(async () => {
    if (!activeDatasetId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const [sum, custRes] = await Promise.all([
        api.getDashboardSummary(activeDatasetId),
        api.listCustomers({
          dataset_id: activeDatasetId,
          risk_level: riskFilter || undefined,
          segment: segmentFilter || undefined,
          sort_by: "risk_score",
          sort_order: sortOrder,
          page: 1,
          page_size: 50,
        }),
      ]);
      setSummary(sum);
      setCustomers(custRes.items || []);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [activeDatasetId, riskFilter, segmentFilter, sortOrder]);

  useEffect(() => {
    loadRisk();
  }, [loadRisk]);

  if (!activeDatasetId && !loading) {
    return (
      <EmptyState
        title="No dataset available for risk analysis"
        description="Upload a dataset or load the demo dataset, then run batch churn prediction to classify risk tiers."
        onLoadDemo={loadDemoData}
        demoLoading={demoLoading}
      />
    );
  }

  if (loading) return <LoadingState label="Loading customer risk distribution..." />;
  if (error) return <AlertBanner type="error" message={error} />;

  const riskMap = Object.fromEntries((summary?.risk_distribution || []).map((r) => [r.name, r.count]));
  const lowCount = riskMap["Low Risk"] || 0;
  const medCount = riskMap["Medium Risk"] || 0;
  const highCount = riskMap["High Risk"] || 0;
  const hasScores = lowCount + medCount + highCount > 0;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard title="High-Risk Customers" value={highCount} subtitle="Prioritize immediate outreach" icon={ShieldAlert} accent="rose" />
        <StatCard title="Medium-Risk Customers" value={medCount} subtitle="Monitor engagement closely" icon={ShieldQuestion} accent="amber" />
        <StatCard title="Low-Risk Customers" value={lowCount} subtitle="Healthy estimated retention" icon={ShieldCheck} accent="emerald" />
      </div>

      {!hasScores && (
        <AlertBanner
          type="warning"
          title="No risk scores computed yet"
          message="Go to Churn Prediction to train a model and execute a batch prediction run."
        />
      )}

      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white"
          >
            <option value="">All Risk Levels</option>
            <option value="High">High Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="Low">Low Risk</option>
          </select>
          <input
            type="text"
            value={segmentFilter}
            onChange={(e) => setSegmentFilter(e.target.value)}
            placeholder="Filter exact segment..."
            className="text-sm border border-slate-300 rounded-lg px-3 py-1.5"
          />
          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value)}
            className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white"
          >
            <option value="desc">Highest Probability First</option>
            <option value="asc">Lowest Probability First</option>
          </select>
        </div>
        <Link to="/retention" className="text-xs font-medium text-indigo-600 hover:underline">
          View Retention Suggestions →
        </Link>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs text-slate-600 uppercase">
              <tr>
                <th className="py-3 px-4">Customer</th>
                <th className="py-3 px-4">Est. Probability</th>
                <th className="py-3 px-4">Risk Tier</th>
                <th className="py-3 px-4">Observed Risk Signals</th>
                <th className="py-3 px-4">Charges</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {customers.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-xs text-slate-500">
                    No customers match the selected risk filter.
                  </td>
                </tr>
              ) : (
                customers.map((c) => {
                  const signals = [];
                  if (c.contract_type && c.contract_type.toLowerCase().includes("month")) signals.push("Month-to-month contract");
                  if (c.tenure_months !== null && c.tenure_months <= 12) signals.push(`Short tenure (${c.tenure_months} mo)`);
                  if ((c.support_tickets || 0) >= 3) signals.push(`${c.support_tickets} support tickets`);
                  if (c.payment_method && c.payment_method.toLowerCase().includes("electronic")) signals.push("Electronic check billing");

                  return (
                    <tr key={c.id} className="hover:bg-slate-50/70">
                      <td className="py-3 px-4">
                        <p className="font-medium text-slate-900">{c.name}</p>
                        <p className="text-xs text-slate-500">{c.segment || "Standard"}</p>
                      </td>
                      <td className="py-3 px-4 font-semibold text-slate-900">
                        {c.risk_score !== null && c.risk_score !== undefined ? `${(c.risk_score * 100).toFixed(1)}%` : "—"}
                      </td>
                      <td className="py-3 px-4">
                        <RiskBadge level={c.risk_level} />
                      </td>
                      <td className="py-3 px-4 text-xs text-slate-600">
                        {signals.length > 0 ? signals.join(" • ") : "No elevated heuristic flags"}
                      </td>
                      <td className="py-3 px-4 text-slate-700">{formatCurrency(c.monthly_charges)}</td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

