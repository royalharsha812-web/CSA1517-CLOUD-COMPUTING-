import { useEffect, useState } from "react";
import { CheckCircle2, FileSpreadsheet, Trash2, UploadCloud } from "lucide-react";
import { AlertBanner } from "../components/AlertBanner";
import { StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";
import { formatBytes, formatDateTime } from "../utils/formatters";

const MAX_MB = 15;

export function DataUploadPage() {
  const {
    datasets,
    activeDatasetId,
    setActiveDatasetId,
    refreshGlobal,
    loadDemoData,
    demoLoading,
    pushNotification,
  } = useAppContext();

  const [selectedFile, setSelectedFile] = useState(null);
  const [datasetName, setDatasetName] = useState("");
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [uploadSuccess, setUploadSuccess] = useState("");

  const [inspectDataset, setInspectDataset] = useState(null);
  const [preview, setPreview] = useState(null);
  const [mapping, setMapping] = useState(null);
  const [validating, setValidating] = useState(false);
  const [validationMsg, setValidationMsg] = useState("");

  useEffect(() => {
    const target = datasets.find((d) => d.id === activeDatasetId) || datasets[0];
    if (!target) {
      setInspectDataset(null);
      setPreview(null);
      setMapping(null);
      return;
    }
    setInspectDataset(target);
    setMapping(target.column_mapping || { feature_columns: [] });
    api
      .previewDataset(target.id, 15)
      .then(setPreview)
      .catch(() => setPreview(null));
  }, [datasets, activeDatasetId]);

  const handleFilePick = (file) => {
    setUploadError("");
    setUploadSuccess("");
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setUploadError("Only .csv files are accepted.");
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setUploadError(`File exceeds the ${MAX_MB} MB upload limit.`);
      return;
    }
    setSelectedFile(file);
    if (!datasetName) {
      setDatasetName(file.name.replace(/\.csv$/i, ""));
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setUploadError("Select a CSV file before uploading.");
      return;
    }
    setUploading(true);
    setUploadProgress(0);
    setUploadError("");
    setUploadSuccess("");
    try {
      const ds = await api.uploadDataset(selectedFile, datasetName, setUploadProgress);
      setUploadSuccess(`Uploaded "${ds.name}" (${ds.row_count} rows, ${ds.column_count} columns). Review column mapping below and click Validate.`);
      pushNotification("CSV Uploaded", `${ds.original_filename} is ready for column mapping.`, "success");
      setSelectedFile(null);
      setDatasetName("");
      await refreshGlobal(ds.id);
    } catch (err) {
      setUploadError(extractErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const toggleFeatureCol = (col) => {
    setMapping((prev) => {
      const current = prev?.feature_columns || [];
      const exists = current.includes(col);
      return {
        ...prev,
        feature_columns: exists ? current.filter((c) => c !== col) : [...current, col],
      };
    });
  };

  const handleValidate = async () => {
    if (!inspectDataset || !mapping) return;
    setValidating(true);
    setValidationMsg("");
    setUploadError("");
    try {
      const updated = await api.validateDataset(inspectDataset.id, {
        mapping,
        sync_customers: true,
      });
      await refreshGlobal(updated.id);
      setValidationMsg(
        updated.validation_report?.training_eligible
          ? "Dataset validated and synced! Ready for analytics and ML model training."
          : "Dataset validated for analytics. Supervised model training is disabled until a binary churn target column is mapped."
      );
      pushNotification("Dataset Validated", `${updated.name} status: ${updated.status}`, "success");
    } catch (err) {
      setUploadError(extractErrorMessage(err));
    } finally {
      setValidating(false);
    }
  };

  const handleDeleteDataset = async (ds) => {
    if (!window.confirm(`Delete dataset "${ds.name}" and its synced customer rows?`)) return;
    try {
      await api.deleteDataset(ds.id);
      pushNotification("Dataset Deleted", `Removed "${ds.name}".`, "info");
      await refreshGlobal();
    } catch (err) {
      setUploadError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      {/* Upload Card */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <form onSubmit={handleUpload} className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Upload Customer CSV Dataset</h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Supports Telco/SaaS churn CSVs up to {MAX_MB} MB. Raw uploads are stored separately from processed data.
              </p>
            </div>
            <button
              type="button"
              onClick={loadDemoData}
              disabled={demoLoading}
              className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              {demoLoading ? "Loading..." : "Load Demo CSV"}
            </button>
          </div>

          {uploadError && <AlertBanner type="error" message={uploadError} />}
          {uploadSuccess && <AlertBanner type="success" message={uploadSuccess} />}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <label className="border-2 border-dashed border-slate-300 rounded-xl p-5 flex flex-col items-center justify-center text-center cursor-pointer hover:border-indigo-400 hover:bg-indigo-50/30 transition-colors">
              <UploadCloud className="w-7 h-7 text-indigo-600 mb-2" />
              <span className="text-sm font-medium text-slate-800">
                {selectedFile ? selectedFile.name : "Choose a CSV file"}
              </span>
              <span className="text-xs text-slate-500 mt-1">
                {selectedFile ? formatBytes(selectedFile.size) : "UTF-8 or Latin-1 .csv file"}
              </span>
              <input
                type="file"
                accept=".csv,text/csv"
                className="hidden"
                onChange={(e) => handleFilePick(e.target.files?.[0])}
              />
            </label>

            <div className="flex flex-col justify-between space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Dataset Display Name</label>
                <input
                  type="text"
                  value={datasetName}
                  onChange={(e) => setDatasetName(e.target.value)}
                  placeholder="e.g., Q4 Enterprise Accounts"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>

              {uploading && (
                <div>
                  <div className="flex justify-between text-xs text-slate-600 mb-1">
                    <span>Uploading...</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="w-full bg-slate-200 h-2 rounded-full overflow-hidden">
                    <div className="bg-indigo-600 h-2 transition-all" style={{ width: `${uploadProgress}%` }} />
                  </div>
                </div>
              )}

              <button
                type="submit"
                disabled={uploading || !selectedFile}
                className="w-full py-2.5 px-4 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
              >
                {uploading ? "Uploading & Profiling..." : "Upload CSV"}
              </button>
            </div>
          </div>
        </form>

        {/* Dataset Inventory */}
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h2 className="text-sm font-semibold text-slate-900">Uploaded Datasets ({datasets.length})</h2>
          <p className="text-xs text-slate-500 mt-0.5">Select a dataset to inspect, map, or delete</p>
          <div className="mt-3 space-y-2 max-h-64 overflow-y-auto">
            {datasets.length === 0 ? (
              <p className="text-xs text-slate-500 py-6 text-center">No datasets uploaded yet.</p>
            ) : (
              datasets.map((ds) => (
                <div
                  key={ds.id}
                  onClick={() => setActiveDatasetId(ds.id)}
                  className={`p-3 rounded-lg border text-xs cursor-pointer transition-colors ${
                    ds.id === inspectDataset?.id
                      ? "border-indigo-500 bg-indigo-50/50"
                      : "border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="font-medium text-slate-900 truncate">{ds.name}</p>
                      <p className="text-slate-500 mt-0.5">
                        {ds.row_count} rows • {ds.column_count} cols • {formatBytes(ds.file_size_bytes)}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDeleteDataset(ds);
                      }}
                      className="p-1 text-slate-400 hover:text-rose-600"
                      title="Delete dataset"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  <div className="mt-2 flex items-center gap-1.5 flex-wrap">
                    {ds.is_demo && <StatusBadge label="Demo" variant="warning" />}
                    <StatusBadge
                      label={ds.status}
                      variant={ds.status === "validated" ? "success" : ds.status === "analytics_only" ? "info" : "neutral"}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Column Mapping & Validation */}
      {inspectDataset && mapping && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200">
            <div>
              <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <FileSpreadsheet className="w-4 h-4 text-indigo-600" />
                Column Mapping &amp; Validation — {inspectDataset.name}
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Stored in {inspectDataset.storage_provider} ({inspectDataset.storage_path}) • Uploaded{" "}
                {formatDateTime(inspectDataset.created_at)}
              </p>
            </div>
            <button
              type="button"
              onClick={handleValidate}
              disabled={validating}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-60 cursor-pointer"
            >
              <CheckCircle2 className="w-4 h-4" />
              {validating ? "Validating..." : "Validate & Sync Customers"}
            </button>
          </div>

          {validationMsg && <AlertBanner type="success" message={validationMsg} />}

          {/* Validation Report Summary */}
          {inspectDataset.validation_report && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1">
                <p className="font-semibold text-slate-800">Quality Audit</p>
                <p>Rows: {inspectDataset.validation_report.row_count} • Columns: {inspectDataset.validation_report.column_count}</p>
                <p>Duplicate rows: {inspectDataset.validation_report.duplicate_rows} • Missing cells: {inspectDataset.validation_report.total_missing_cells}</p>
                <p>
                  Training Eligible:{" "}
                  <strong className={inspectDataset.validation_report.training_eligible ? "text-emerald-700" : "text-amber-700"}>
                    {inspectDataset.validation_report.training_eligible ? "Yes" : "No (Analytics Only)"}
                  </strong>
                </p>
              </div>
              <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1">
                <p className="font-semibold text-slate-800">Validation Notes &amp; Warnings</p>
                {[...(inspectDataset.validation_report.warnings || []), ...(inspectDataset.validation_report.notes || [])].map(
                  (msg, idx) => (
                    <p key={idx} className="text-slate-600">
                      • {msg}
                    </p>
                  )
                )}
              </div>
            </div>
          )}

          {/* Mapping Dropdowns */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            {[
              ["target_column", "Churn Target Column (Binary)"],
              ["customer_id_column", "Customer ID Column"],
              ["name_column", "Customer Name Column"],
              ["segment_column", "Segment / Plan Column"],
              ["contract_column", "Contract Type Column"],
              ["tenure_column", "Tenure (Months) Column"],
              ["monthly_charges_column", "Monthly Charges Column"],
              ["total_charges_column", "Total Charges Column"],
              ["payment_method_column", "Payment Method Column"],
              ["support_tickets_column", "Support Tickets Column"],
            ].map(([field, label]) => (
              <div key={field}>
                <label className="block font-medium text-slate-700 mb-1">{label}</label>
                <select
                  value={mapping[field] || ""}
                  onChange={(e) => setMapping({ ...mapping, [field]: e.target.value || null })}
                  className="w-full px-2.5 py-2 border border-slate-300 rounded-lg bg-white text-slate-800"
                >
                  <option value="">— Not Mapped —</option>
                  {inspectDataset.columns.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
            ))}
          </div>

          {/* Predictive Feature Selection */}
          <div>
            <p className="text-xs font-semibold text-slate-800 mb-2">
              Predictive Feature Columns ({mapping.feature_columns?.length || 0} selected)
            </p>
            <div className="flex flex-wrap gap-2">
              {inspectDataset.columns
                .filter((c) => c !== mapping.target_column)
                .map((col) => {
                  const active = (mapping.feature_columns || []).includes(col);
                  return (
                    <button
                      key={col}
                      type="button"
                      onClick={() => toggleFeatureCol(col)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors cursor-pointer ${
                        active
                          ? "bg-indigo-50 border-indigo-300 text-indigo-700"
                          : "bg-white border-slate-200 text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {col}
                    </button>
                  );
                })}
            </div>
          </div>

          {/* Column Profiles & Preview */}
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 pt-2">
            <div>
              <h3 className="text-xs font-semibold text-slate-800 mb-2">Column Profiles &amp; Missingness</h3>
              <div className="border border-slate-200 rounded-lg overflow-x-auto max-h-72">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                    <tr>
                      <th className="py-2 px-3">Column</th>
                      <th className="py-2 px-3">Type</th>
                      <th className="py-2 px-3">Missing</th>
                      <th className="py-2 px-3">Unique</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {inspectDataset.column_profiles.map((p) => (
                      <tr key={p.original_name}>
                        <td className="py-2 px-3 font-medium text-slate-800">{p.original_name}</td>
                        <td className="py-2 px-3 text-slate-600">{p.inferred_type}</td>
                        <td className="py-2 px-3 text-slate-600">
                          {p.missing_count} ({p.missing_pct}%)
                        </td>
                        <td className="py-2 px-3 text-slate-600">{p.unique_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div>
              <h3 className="text-xs font-semibold text-slate-800 mb-2">Dataset Preview (First 15 Rows)</h3>
              <div className="border border-slate-200 rounded-lg overflow-x-auto max-h-72">
                {preview && preview.rows.length > 0 ? (
                  <table className="w-full text-left text-xs whitespace-nowrap">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
                      <tr>
                        {preview.columns.slice(0, 7).map((col) => (
                          <th key={col} className="py-2 px-3">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {preview.rows.map((row, idx) => (
                        <tr key={idx}>
                          {preview.columns.slice(0, 7).map((col) => (
                            <td key={col} className="py-1.5 px-3 text-slate-700">
                              {row[col] !== null && row[col] !== undefined ? String(row[col]) : "—"}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <p className="text-xs text-slate-500 p-4">Preview unavailable.</p>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

