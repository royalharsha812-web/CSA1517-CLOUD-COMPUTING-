import { useEffect, useState } from "react";
import { Cloud, CheckCircle2, Server, Sliders } from "lucide-react";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";

export function SettingsPage() {
  const { refreshGlobal, pushNotification } = useAppContext();
  const [status, setStatus] = useState(null);
  const [health, setHealth] = useState(null);
  const [displayName, setDisplayName] = useState("");
  const [lowThreshold, setLowThreshold] = useState("0.30");
  const [highThreshold, setHighThreshold] = useState("0.65");
  const [saving, setSaving] = useState(false);

  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [st, hl] = await Promise.all([api.getSettingsStatus(), api.getHealth()]);
        setStatus(st);
        setHealth(hl);
        setDisplayName(st.user_profile?.display_name || "");
        setLowThreshold(String(st.risk_threshold_low));
        setHighThreshold(String(st.risk_threshold_high));
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    const low = Number(lowThreshold);
    const high = Number(highThreshold);
    if (Number.isNaN(low) || Number.isNaN(high) || low >= high) {
      setError("Low risk threshold must be strictly lower than high risk threshold.");
      return;
    }
    setSaving(true);
    try {
      await api.updatePreferences({
        display_name: displayName.trim() || undefined,
        low_risk_threshold: low,
        high_risk_threshold: high,
      });
      await refreshGlobal();
      setMessage("Risk thresholds and workspace preferences saved.");
      pushNotification("Settings Updated", `Risk thresholds set to ${low} / ${high}.`, "success");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Checking backend & database status..." />;

  return (
    <div className="space-y-6">
      {error && <AlertBanner type="error" message={error} />}
      {message && <AlertBanner type="success" message={message} />}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Backend & Database Status */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Server className="w-4 h-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900">Backend &amp; PostgreSQL Status</h2>
          </div>

          <div className="space-y-2.5 text-xs">
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
              <span className="text-slate-600">API Connection</span>
              <StatusBadge
                label={health?.status === "healthy" ? "Connected (Healthy)" : "Degraded / Disconnected"}
                variant={health?.status === "healthy" ? "success" : "high"}
              />
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
              <span className="text-slate-600">Primary Database</span>
              <StatusBadge
                label={status?.data_label || "PostgreSQL"}
                variant={status?.cloud_configured?.postgresql ? "success" : "warning"}
              />
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
              <span className="text-slate-600">Object / File Storage</span>
              <StatusBadge
                label={status?.storage_label || "Local Filesystem"}
                variant={status?.storage_provider === "gcs" ? "success" : "info"}
              />
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between">
              <span className="text-slate-600">Access Mode</span>
              <StatusBadge label="Open Workspace (No Auth)" variant="info" />
            </div>
          </div>

          <div className="pt-2">
            <p className="text-xs font-semibold text-slate-800 flex items-center gap-1.5 mb-2">
              <Cloud className="w-3.5 h-3.5 text-indigo-600" />
              Configuration Notes
            </p>
            <ul className="space-y-1.5 text-xs text-slate-600">
              {(status?.guidance || []).map((line, i) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="w-3.5 h-3.5 text-slate-400 mt-0.5 shrink-0" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Profile & Threshold Preferences */}
        <form onSubmit={handleSave} className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Sliders className="w-4 h-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900">Workspace Profile &amp; Risk Band Thresholds</h2>
          </div>

          <div className="space-y-3 text-sm">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Analyst Display Name</label>
              <input
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Workspace Email</label>
              <input
                type="text"
                disabled
                value={status?.user_profile?.email || ""}
                className="w-full px-3 py-2 border border-slate-200 rounded-lg bg-slate-50 text-slate-500"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Low / Medium Cutoff (0.05 - 0.50)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.05"
                  max="0.50"
                  value={lowThreshold}
                  onChange={(e) => setLowThreshold(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Medium / High Cutoff (0.40 - 0.95)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.40"
                  max="0.95"
                  value={highThreshold}
                  onChange={(e) => setHighThreshold(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
            </div>
            <p className="text-xs text-slate-500">
              Probabilities below {lowThreshold} are classified as Low Risk; probabilities at or above {highThreshold} are classified as High Risk.
            </p>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="px-4 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
          >
            {saving ? "Saving Preferences..." : "Save Settings"}
          </button>
        </form>
      </div>
    </div>
  );
}
