import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";

export function CustomerAnalyticsPage() {
  const { activeDatasetId, loadDemoData, demoLoading } = useAppContext();
  const [analytics, setAnalytics] = useState(null);
  const [filters, setFilters] = useState({
    segment: "",
    contract_type: "",
    payment_method: "",
    risk_level: "",
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setFilters({ segment: "", contract_type: "", payment_method: "", risk_level: "" });
  }, [activeDatasetId]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await api.getAnalyticsOverview({
          dataset_id: activeDatasetId || undefined,
          segment: filters.segment || undefined,
          contract_type: filters.contract_type || undefined,
          payment_method: filters.payment_method || undefined,
          risk_level: filters.risk_level || undefined,
        });
        if (!cancelled) setAnalytics(data);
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
  }, [activeDatasetId, filters]);

  if (loading) return <LoadingState label="Generating customer relationship analytics..." />;
  if (error) return <AlertBanner type="error" title="Analytics failed to load" message={error} />;
  if (!analytics || !analytics.has_data) {
    return (
      <EmptyState
        title="No analytics data available"
        description="Upload and validate a dataset or load the demo dataset to view interactive churn and segment breakdowns."
        onLoadDemo={loadDemoData}
        demoLoading={demoLoading}
      />
    );
  }

  const { available_filters: opts } = analytics;

  return (
    <div className="space-y-5">
      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          {opts.segments.length > 0 && (
            <select
              value={filters.segment}
              onChange={(e) => setFilters({ ...filters, segment: e.target.value })}
              className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white"
            >
              <option value="">All Segments</option>
              {opts.segments.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          )}
          {opts.contract_types.length > 0 && (
            <select
              value={filters.contract_type}
              onChange={(e) => setFilters({ ...filters, contract_type: e.target.value })}
              className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white"
            >
              <option value="">All Contracts</option>
              {opts.contract_types.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          )}
          {opts.payment_methods.length > 0 && (
            <select
              value={filters.payment_method}
              onChange={(e) => setFilters({ ...filters, payment_method: e.target.value })}
              className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white"
            >
              <option value="">All Payment Methods</option>
              {opts.payment_methods.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          )}
          {opts.risk_levels.length > 0 && (
            <select
              value={filters.risk_level}
              onChange={(e) => setFilters({ ...filters, risk_level: e.target.value })}
              className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white"
            >
              <option value="">All Risk Levels</option>
              {opts.risk_levels.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          )}
        </div>
        <span className="text-xs font-medium text-slate-600">
          Filtered Customers: <strong>{analytics.total_filtered_customers}</strong>
        </span>
      </div>

      {/* Unavailable Charts Notices */}
      {analytics.unavailable_charts?.length > 0 && (
        <AlertBanner
          type="info"
          title="Some charts are hidden for this dataset"
          message={analytics.unavailable_charts.map((u) => `${u.title}: ${u.reason}`).join(" | ")}
        />
      )}

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {analytics.churn_by_contract.length > 0 && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900">Churn Rate by Contract Type (%)</h2>
            <p className="text-xs text-slate-500 mt-0.5">Observed churn rate grouped by contract</p>
            <div className="h-64 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.churn_by_contract}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} unit="%" />
                  <Tooltip formatter={(val) => [`${val}%`, "Churn Rate"]} />
                  <Bar dataKey="churn_rate_pct" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {analytics.churn_by_tenure_band.length > 0 && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900">Churn Rate by Tenure Band (%)</h2>
            <p className="text-xs text-slate-500 mt-0.5">Cohort churn rate across customer tenure</p>
            <div className="h-64 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.churn_by_tenure_band}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} unit="%" />
                  <Tooltip formatter={(val) => [`${val}%`, "Churn Rate"]} />
                  <Bar dataKey="churn_rate_pct" fill="#e11d48" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {analytics.churn_by_payment_method.length > 0 && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900">Churn Rate by Payment Method (%)</h2>
            <p className="text-xs text-slate-500 mt-0.5">Billing channel correlation with historical churn</p>
            <div className="h-64 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.churn_by_payment_method} layout="vertical" margin={{ left: 25 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tick={{ fontSize: 11 }} unit="%" />
                  <YAxis dataKey="name" type="category" tick={{ fontSize: 11 }} width={140} />
                  <Tooltip formatter={(val) => [`${val}%`, "Churn Rate"]} />
                  <Bar dataKey="churn_rate_pct" fill="#f59e0b" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {analytics.customer_by_segment.length > 0 && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900">Customers by Segment / Plan</h2>
            <p className="text-xs text-slate-500 mt-0.5">Total customer count per segment</p>
            <div className="h-64 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.customer_by_segment}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="total" name="Customers" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {analytics.tenure_distribution.length > 0 && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900">Tenure Distribution</h2>
            <p className="text-xs text-slate-500 mt-0.5">Customer volume across tenure bands</p>
            <div className="h-60 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.tenure_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="band" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="customers" fill="#6366f1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {analytics.charges_distribution.length > 0 && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900">Monthly Charges Distribution</h2>
            <p className="text-xs text-slate-500 mt-0.5">Customer count across billing tiers</p>
            <div className="h-60 mt-4">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.charges_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="range" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="customers" fill="#10b981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

