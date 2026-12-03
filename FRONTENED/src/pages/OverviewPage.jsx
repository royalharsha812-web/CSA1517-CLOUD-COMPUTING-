import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  DollarSign,
  ShieldAlert,
  TrendingDown,
  UserCheck,
  Users,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { StatCard } from "../components/StatCard";
import { RiskBadge, StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";
import { formatCurrency, formatDateTime, formatPercent } from "../utils/formatters";

export function OverviewPage() {
  const { activeDatasetId, loadDemoData, demoLoading } = useAppContext();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await api.getDashboardSummary(activeDatasetId);
        if (!cancelled) setSummary(data);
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

  if (loading) return <LoadingState label="Calculating overview metrics..." />;
  if (error) return <AlertBanner type="error" title="Could not load dashboard summary" message={error} />;
  if (!summary || !summary.has_data) {
    return (
      <EmptyState
        title="Welcome to ClientPulse Analytics"
        description="No customer dataset is loaded yet. Upload your CSV file to inspect real customer metrics, or load the clearly labelled sample dataset to explore the platform."
        onLoadDemo={loadDemoData}
        demoLoading={demoLoading}
      />
    );
  }

  const { kpis } = summary;

  return (
    <div className="space-y-6">
      {/* Dataset Status Strip */}
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 text-sm">
          <span className="font-medium text-slate-900">{summary.dataset_name}</span>
          {summary.is_demo && <StatusBadge label="Demo Data" variant="warning" />}
          <StatusBadge
            label={summary.dataset_status === "validated" ? "Training Ready" : "Analytics Only"}
            variant={summary.dataset_status === "validated" ? "success" : "info"}
          />
          <span className="text-xs text-slate-500">Last updated: {formatDateTime(summary.last_updated)}</span>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <Link to="/upload" className="text-indigo-600 font-medium hover:text-indigo-700">
            Manage Datasets
          </Link>
          <Link to="/prediction" className="text-indigo-600 font-medium hover:text-indigo-700">
            Train &amp; Predict →
          </Link>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-6 gap-4">
        <StatCard title="Total Customers" value={kpis.total_customers.toLocaleString()} icon={Users} accent="indigo" />
        <StatCard
          title="Active / Retained"
          value={kpis.churn_rate_pct !== null ? kpis.active_customers.toLocaleString() : "N/A"}
          subtitle={kpis.churn_rate_pct === null ? "No churn target mapped" : "Retained accounts"}
          icon={UserCheck}
          accent="emerald"
        />
        <StatCard
          title="Churned Customers"
          value={kpis.churn_rate_pct !== null ? kpis.churned_customers.toLocaleString() : "N/A"}
          subtitle={kpis.churn_rate_pct === null ? "No churn target mapped" : "Observed churned"}
          icon={TrendingDown}
          accent="rose"
        />
        <StatCard
          title="Overall Churn Rate"
          value={kpis.churn_rate_pct !== null ? formatPercent(kpis.churn_rate_pct) : "N/A"}
          subtitle="Observed dataset rate"
          icon={AlertTriangle}
          accent="amber"
        />
        <StatCard
          title="High-Risk Accounts"
          value={kpis.high_risk_customers.toLocaleString()}
          subtitle={kpis.high_risk_customers === 0 ? "Run prediction to score" : "Estimated High risk"}
          icon={ShieldAlert}
          accent="rose"
        />
        <StatCard
          title="Avg Tenure / Charge"
          value={kpis.avg_tenure_months !== null ? `${kpis.avg_tenure_months} mo` : "N/A"}
          subtitle={kpis.avg_monthly_charges !== null ? `${formatCurrency(kpis.avg_monthly_charges)} / mo avg` : "Charges unavailable"}
          icon={kpis.avg_tenure_months !== null ? Clock : DollarSign}
          accent="slate"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Churn vs Retained */}
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-semibold text-slate-900">Churn vs. Retained Distribution</h2>
          <p className="text-xs text-slate-500 mt-0.5">Actual target counts in the active dataset</p>
          <div className="h-60 mt-4">
            {summary.churn_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={summary.churn_distribution}
                    dataKey="count"
                    nameKey="name"
                    innerRadius={52}
                    outerRadius={82}
                    paddingAngle={3}
                    label={({ name, count }) => `${name}: ${count}`}
                  >
                    {summary.churn_distribution.map((entry) => (
                      <Cell key={entry.name} fill={entry.fill} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-500 text-center px-4">
                No churn target column is mapped for this dataset.
              </div>
            )}
          </div>
        </div>

        {/* Churn-Risk Distribution */}
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-semibold text-slate-900">Estimated Churn-Risk Tiers</h2>
          <p className="text-xs text-slate-500 mt-0.5">Generated from model predictions (estimates only)</p>
          <div className="h-60 mt-4">
            {summary.risk_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.risk_distribution} margin={{ top: 10, right: 12, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                    {summary.risk_distribution.map((entry) => (
                      <Cell key={entry.name} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex flex-col items-center justify-center text-xs text-slate-500 text-center px-4 gap-2">
                <p>No batch risk scores calculated yet for this dataset.</p>
                <Link to="/prediction" className="text-indigo-600 font-medium hover:underline">
                  Train a model and run batch scoring →
                </Link>
              </div>
            )}
          </div>
        </div>

        {/* Segment Distribution */}
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-semibold text-slate-900">Customer Segment Distribution</h2>
          <p className="text-xs text-slate-500 mt-0.5">Customer count across segments or plans</p>
          <div className="h-60 mt-4">
            {summary.segment_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={summary.segment_distribution}
                  layout="vertical"
                  margin={{ top: 5, right: 16, left: 10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tick={{ fontSize: 11 }} allowDecimals={false} />
                  <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} width={100} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#4f46e5" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-500">
                Segment breakdown unavailable.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Tables: High-Risk Preview & Recent Prediction Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">High-Risk Customer Preview</h2>
              <p className="text-xs text-slate-500">Customers with the highest estimated churn probability</p>
            </div>
            <Link to="/risk" className="text-xs font-medium text-indigo-600 hover:text-indigo-700 inline-flex items-center gap-1">
              View All <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {summary.high_risk_preview.length === 0 ? (
            <p className="text-xs text-slate-500 py-8 text-center">
              No high-risk accounts scored yet. Run batch prediction on the Churn Prediction page.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="py-2 pr-3 font-medium">Customer</th>
                    <th className="py-2 px-3 font-medium">Segment</th>
                    <th className="py-2 px-3 font-medium">Est. Probability</th>
                    <th className="py-2 pl-3 font-medium">Risk Tier</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {summary.high_risk_preview.map((cust) => (
                    <tr key={cust.id}>
                      <td className="py-2.5 pr-3 font-medium text-slate-800">{cust.name}</td>
                      <td className="py-2.5 px-3 text-slate-600">{cust.segment || "—"}</td>
                      <td className="py-2.5 px-3 font-semibold text-rose-600">
                        {cust.risk_score !== null && cust.risk_score !== undefined
                          ? `${(cust.risk_score * 100).toFixed(1)}%`
                          : "—"}
                      </td>
                      <td className="py-2.5 pl-3">
                        <RiskBadge level={cust.risk_level} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Recent Prediction Activity</h2>
              <p className="text-xs text-slate-500">Latest single and batch scoring runs</p>
            </div>
            <Link to="/history" className="text-xs font-medium text-indigo-600 hover:text-indigo-700 inline-flex items-center gap-1">
              Full History <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {summary.recent_predictions.length === 0 ? (
            <p className="text-xs text-slate-500 py-8 text-center">No prediction runs recorded yet.</p>
          ) : (
            <div className="space-y-2.5">
              {summary.recent_predictions.map((run) => (
                <div
                  key={run.id}
                  className="p-3 rounded-lg bg-slate-50 border border-slate-200/80 flex items-center justify-between gap-3 text-xs"
                >
                  <div>
                    <p className="font-medium text-slate-900">
                      {run.model_name} <span className="text-slate-500">({run.run_type})</span>
                    </p>
                    <p className="text-slate-500 mt-0.5">
                      {run.total_processed} customer(s) • {formatDateTime(run.created_at)}
                    </p>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="font-semibold text-rose-600">{run.high_risk_count} High</span>
                    <span className="text-slate-400 mx-1">/</span>
                    <span className="text-slate-600">{run.total_processed} Total</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

