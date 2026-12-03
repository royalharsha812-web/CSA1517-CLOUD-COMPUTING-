import { useCallback, useEffect, useState } from "react";
import { BrainCircuit, Play, Sparkles, Users } from "lucide-react";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { RiskBadge, StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";
import { formatDateTime } from "../utils/formatters";

export function ChurnPredictionPage() {
  const { activeDataset, activeDatasetId, loadDemoData, demoLoading, pushNotification } = useAppContext();
  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState("");
  const [customers, setCustomers] = useState([]);
  const [selectedCustomerId, setSelectedCustomerId] = useState("");

  // Training config
  const [algorithm, setAlgorithm] = useState("random_forest");
  const [modelName, setModelName] = useState("");
  const [imbalanceStrategy, setImbalanceStrategy] = useState("none");
  const [testSize, setTestSize] = useState("0.2");
  const [training, setTraining] = useState(false);

  // Prediction state
  const [singleResult, setSingleResult] = useState(null);
  const [batchResult, setBatchResult] = useState(null);
  const [predictingSingle, setPredictingSingle] = useState(false);
  const [predictingBatch, setPredictingBatch] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    if (!activeDatasetId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const [mdlList, custList] = await Promise.all([
        api.listModels(activeDatasetId),
        api.listCustomers({ dataset_id: activeDatasetId, page: 1, page_size: 100 }),
      ]);
      setModels(mdlList);
      setCustomers(custList.items || []);
      if (mdlList.length > 0) {
        setSelectedModelId((cur) => (cur && mdlList.some((m) => m.id === cur) ? cur : mdlList[0].id));
      } else {
        setSelectedModelId("");
      }
      if (custList.items?.length > 0) {
        setSelectedCustomerId((cur) =>
          cur && custList.items.some((c) => c.id === cur) ? cur : custList.items[0].id
        );
      } else {
        setSelectedCustomerId("");
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [activeDatasetId]);

  useEffect(() => {
    setSingleResult(null);
    setBatchResult(null);
    loadData();
  }, [loadData]);

  const activeModel = models.find((m) => m.id === selectedModelId) || null;
  const trainingEligible = Boolean(activeDataset?.validation_report?.training_eligible);

  const handleTrain = async (e) => {
    e.preventDefault();
    setTraining(true);
    setError("");
    try {
      const trained = await api.trainModel({
        dataset_id: activeDatasetId,
        algorithm,
        model_name: modelName.trim() || undefined,
        test_size: Number(testSize),
        class_imbalance_strategy: imbalanceStrategy,
      });
      setModelName("");
      await loadData();
      setSelectedModelId(trained.id);
      pushNotification(
        "Model Trained",
        `${trained.name} (${trained.version}) achieved F1 ${(trained.metrics.f1_score * 100).toFixed(1)}%.`,
        "success"
      );
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setTraining(false);
    }
  };

  const handleSinglePredict = async () => {
    if (!selectedModelId || !selectedCustomerId) return;
    setPredictingSingle(true);
    setError("");
    try {
      const res = await api.predictSingle({
        model_id: selectedModelId,
        customer_id: selectedCustomerId,
        save_to_history: true,
      });
      setSingleResult(res);
      pushNotification(
        "Single Prediction Saved",
        `${res.prediction.customer_label}: ${res.prediction.churn_probability_pct}% (${res.prediction.risk_level} Risk)`,
        "info"
      );
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setPredictingSingle(false);
    }
  };

  const handleBatchPredict = async () => {
    if (!selectedModelId || !activeDatasetId) return;
    setPredictingBatch(true);
    setError("");
    try {
      const res = await api.predictBatch({
        model_id: selectedModelId,
        dataset_id: activeDatasetId,
      });
      setBatchResult(res);
      pushNotification(
        "Batch Prediction Completed",
        `Scored ${res.run.total_processed} customers (${res.run.high_risk_count} High risk).`,
        "success"
      );
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setPredictingBatch(false);
    }
  };

  if (!activeDatasetId && !loading) {
    return (
      <EmptyState
        title="No dataset loaded for ML training"
        description="Upload a validated dataset with a binary churn target column or load the demo dataset to train models and run predictions."
        onLoadDemo={loadDemoData}
        demoLoading={demoLoading}
      />
    );
  }

  if (loading) return <LoadingState label="Loading ML models and customer records..." />;

  return (
    <div className="space-y-6">
      <AlertBanner
        type="info"
        title="Probabilistic Decision Support Notice"
        message="Churn predictions are statistical probability estimates based on historical patterns—not guarantees of customer behavior."
      />

      {error && <AlertBanner type="error" message={error} />}

      {!trainingEligible && (
        <AlertBanner
          type="warning"
          title="Supervised Training Disabled for Active Dataset"
          message="The active dataset either has not been validated yet or lacks a valid binary churn target column. Visit Data Upload to map and validate a target column."
        />
      )}

      {/* Training & Model Evaluation */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <form onSubmit={handleTrain} className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <div className="flex items-center gap-2">
            <BrainCircuit className="w-4 h-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900">Train Churn Model</h2>
          </div>

          <div className="space-y-3 text-xs">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Algorithm</label>
              <select
                value={algorithm}
                onChange={(e) => setAlgorithm(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white text-sm"
              >
                <option value="random_forest">Random Forest Classifier</option>
                <option value="logistic_regression">Logistic Regression</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Model Name (Optional)</label>
              <input
                type="text"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                placeholder="e.g., Q4 Retention Classifier"
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block font-medium text-slate-700 mb-1">Test Split</label>
                <select
                  value={testSize}
                  onChange={(e) => setTestSize(e.target.value)}
                  className="w-full px-2.5 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  <option value="0.2">20% Test</option>
                  <option value="0.25">25% Test</option>
                  <option value="0.3">30% Test</option>
                </select>
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Class Imbalance</label>
                <select
                  value={imbalanceStrategy}
                  onChange={(e) => setImbalanceStrategy(e.target.value)}
                  className="w-full px-2.5 py-2 border border-slate-300 rounded-lg bg-white"
                >
                  <option value="none">None (Standard)</option>
                  <option value="balanced">Balanced Weights</option>
                </select>
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={training || !trainingEligible}
            className="w-full py-2.5 px-4 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
          >
            {training ? "Training Pipeline..." : "Train & Evaluate Model"}
          </button>
        </form>

        {/* Model Evaluation Card */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Trained Model Evaluation</h2>
              <p className="text-xs text-slate-500">Select a versioned model to inspect metrics and score customers</p>
            </div>
            {models.length > 0 && (
              <select
                value={selectedModelId}
                onChange={(e) => setSelectedModelId(e.target.value)}
                className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 bg-white font-medium"
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} ({m.version}) — F1 {(m.metrics.f1_score * 100).toFixed(1)}%
                  </option>
                ))}
              </select>
            )}
          </div>

          {!activeModel ? (
            <p className="text-xs text-slate-500 py-10 text-center">
              No models trained for this dataset yet. Use the training panel on the left to train Logistic Regression or Random Forest.
            </p>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                {[
                  ["Accuracy", `${(activeModel.metrics.accuracy * 100).toFixed(1)}%`],
                  ["Precision", `${(activeModel.metrics.precision * 100).toFixed(1)}%`],
                  ["Recall", `${(activeModel.metrics.recall * 100).toFixed(1)}%`],
                  ["F1-Score", `${(activeModel.metrics.f1_score * 100).toFixed(1)}%`],
                  ["ROC-AUC", activeModel.metrics.roc_auc !== null ? activeModel.metrics.roc_auc.toFixed(3) : "N/A"],
                ].map(([label, val]) => (
                  <div key={label} className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <p className="text-[11px] text-slate-500 uppercase">{label}</p>
                    <p className="text-lg font-semibold text-slate-900 mt-0.5">{val}</p>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
                  <p className="font-semibold text-slate-800 mb-2">Confusion Matrix (Test Set: {activeModel.test_rows} rows)</p>
                  <table className="w-full text-center border-collapse">
                    <thead>
                      <tr className="text-slate-500">
                        <th className="p-1" />
                        <th className="p-1">Pred: Stay (0)</th>
                        <th className="p-1">Pred: Churn (1)</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td className="p-1 text-left font-medium text-slate-700">Actual: Stay (0)</td>
                        <td className="p-2 bg-emerald-50 border border-slate-200 font-semibold">{activeModel.metrics.confusion_matrix[0][0]}</td>
                        <td className="p-2 bg-amber-50 border border-slate-200">{activeModel.metrics.confusion_matrix[0][1]}</td>
                      </tr>
                      <tr>
                        <td className="p-1 text-left font-medium text-slate-700">Actual: Churn (1)</td>
                        <td className="p-2 bg-amber-50 border border-slate-200">{activeModel.metrics.confusion_matrix[1][0]}</td>
                        <td className="p-2 bg-indigo-50 border border-slate-200 font-semibold">{activeModel.metrics.confusion_matrix[1][1]}</td>
                      </tr>
                    </tbody>
                  </table>
                  <p className="mt-2 text-[11px] text-slate-500">{activeModel.metrics.evaluation_note}</p>
                </div>

                <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
                  <p className="font-semibold text-slate-800 mb-2">Top Model Feature Contributions</p>
                  <div className="space-y-1.5 max-h-36 overflow-y-auto">
                    {activeModel.feature_importance.slice(0, 6).map((fi) => (
                      <div key={fi.feature} className="flex items-center justify-between gap-2">
                        <span className="text-slate-700 truncate">{fi.feature}</span>
                        <span className="font-medium text-slate-900 shrink-0">
                          {(fi.importance * 100).toFixed(1)}%
                          {fi.raw_coefficient !== null && fi.raw_coefficient !== undefined
                            ? ` (${fi.raw_coefficient >= 0 ? "+" : ""}${fi.raw_coefficient})`
                            : ""}
                        </span>
                      </div>
                    ))}
                  </div>
                  <p className="mt-2 text-[11px] text-slate-500">{activeModel.explainability_disclaimer}</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Single & Batch Prediction Controls */}
      {activeModel && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {/* Single Customer Scoring */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-600" />
              <h2 className="text-sm font-semibold text-slate-900">Single-Customer Churn Prediction</h2>
            </div>
            <div className="flex flex-wrap gap-2">
              <select
                value={selectedCustomerId}
                onChange={(e) => setSelectedCustomerId(e.target.value)}
                className="flex-1 min-w-[200px] px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
              >
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.external_customer_id || c.id})
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={handleSinglePredict}
                disabled={predictingSingle || !selectedCustomerId}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 cursor-pointer"
              >
                <Play className="w-4 h-4" />
                {predictingSingle ? "Scoring..." : "Predict Churn"}
              </button>
            </div>

            {singleResult && (
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-xs text-slate-500">Customer</p>
                    <p className="text-sm font-semibold text-slate-900">{singleResult.prediction.customer_label}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-500">Estimated Churn Probability</p>
                    <div className="flex items-center gap-2 justify-end mt-0.5">
                      <span className="text-xl font-bold text-slate-900">
                        {singleResult.prediction.churn_probability_pct}%
                      </span>
                      <RiskBadge level={singleResult.prediction.risk_level} />
                    </div>
                  </div>
                </div>
                <p className="text-[11px] text-slate-500">
                  Model: {singleResult.model.name} ({singleResult.model.version}) •{" "}
                  {formatDateTime(singleResult.prediction.created_at)}
                </p>
                {singleResult.prediction.top_factors?.length > 0 && (
                  <div className="pt-2 border-t border-slate-200">
                    <p className="text-xs font-semibold text-slate-700 mb-1.5">Influential Estimated Factors</p>
                    <ul className="space-y-1 text-xs text-slate-600">
                      {singleResult.prediction.top_factors.map((f) => (
                        <li key={f.feature}>• {f.description}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Batch Dataset Scoring */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Users className="w-4 h-4 text-indigo-600" />
              <h2 className="text-sm font-semibold text-slate-900">Batch Dataset Scoring</h2>
            </div>
            <p className="text-xs text-slate-600">
              Score all {activeDataset?.row_count || 0} customers in <strong>{activeDataset?.name}</strong> using{" "}
              <strong>{activeModel.name}</strong> ({activeModel.version}) and update risk tiers across dashboards.
            </p>
            <button
              type="button"
              onClick={handleBatchPredict}
              disabled={predictingBatch}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-slate-900 text-white text-sm font-medium hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
            >
              {predictingBatch ? "Running Batch Prediction..." : "Run Batch Churn Prediction"}
            </button>

            {batchResult && (
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900">Batch Run Completed</span>
                  <StatusBadge label={`${batchResult.run.total_processed} Scored`} variant="success" />
                </div>
                <div className="grid grid-cols-3 gap-2 pt-1">
                  <div className="p-2 rounded bg-rose-50 text-rose-800 font-medium text-center">
                    High: {batchResult.run.high_risk_count}
                  </div>
                  <div className="p-2 rounded bg-amber-50 text-amber-800 font-medium text-center">
                    Medium: {batchResult.run.medium_risk_count}
                  </div>
                  <div className="p-2 rounded bg-emerald-50 text-emerald-800 font-medium text-center">
                    Low: {batchResult.run.low_risk_count}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

