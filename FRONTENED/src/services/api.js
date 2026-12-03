import axios from "axios";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

export function extractErrorMessage(err) {
  if (err?.response?.data?.message) return err.response.data.message;
  if (err?.response?.data?.detail) {
    const detail = err.response.data.detail;
    return typeof detail === "string" ? detail : JSON.stringify(detail);
  }
  if (err?.code === "ERR_NETWORK" || err?.message === "Network Error") {
    return `Network Error reaching ${API_BASE_URL} — verify the backend is running/awake, VITE_API_BASE_URL is rebuilt, and CORS_ORIGINS on the backend includes ${window.location.origin}.`;
  }
  if (err?.message) return err.message;
  return "An unexpected network error occurred.";
}

export const api = {
  // Health & Settings
  getHealth: () => apiClient.get("/api/health").then((r) => r.data),
  getSettingsStatus: () => apiClient.get("/api/settings/status").then((r) => r.data),
  updatePreferences: (payload) => apiClient.put("/api/settings/preferences", payload).then((r) => r.data),

  // Dashboard & Analytics
  getDashboardSummary: (datasetId) =>
    apiClient.get("/api/dashboard/summary", { params: datasetId ? { dataset_id: datasetId } : {} }).then((r) => r.data),
  getAnalyticsOverview: (params) => apiClient.get("/api/analytics/overview", { params }).then((r) => r.data),

  // Datasets
  listDatasets: () => apiClient.get("/api/datasets").then((r) => r.data),
  getDataset: (datasetId) => apiClient.get(`/api/datasets/${datasetId}`).then((r) => r.data),
  previewDataset: (datasetId, limit = 25) =>
    apiClient.get(`/api/datasets/${datasetId}/preview`, { params: { limit } }).then((r) => r.data),
  uploadDataset: (file, datasetName, onProgress) => {
    const form = new FormData();
    form.append("file", file);
    if (datasetName) form.append("dataset_name", datasetName);
    return apiClient
      .post("/api/datasets/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded / evt.total) * 100));
          }
        },
      })
      .then((r) => r.data);
  },
  loadDemoDataset: () => apiClient.post("/api/datasets/demo").then((r) => r.data),
  validateDataset: (datasetId, payload) =>
    apiClient.post(`/api/datasets/${datasetId}/validate`, payload).then((r) => r.data),
  deleteDataset: (datasetId) => apiClient.delete(`/api/datasets/${datasetId}`).then((r) => r.data),

  // Customers
  listCustomers: (params) => apiClient.get("/api/customers", { params }).then((r) => r.data),
  getCustomer: (customerId) => apiClient.get(`/api/customers/${customerId}`).then((r) => r.data),
  createCustomer: (payload) => apiClient.post("/api/customers", payload).then((r) => r.data),
  updateCustomer: (customerId, payload) => apiClient.put(`/api/customers/${customerId}`, payload).then((r) => r.data),
  deleteCustomer: (customerId) => apiClient.delete(`/api/customers/${customerId}`).then((r) => r.data),

  // ML Models
  trainModel: (payload) => apiClient.post("/api/models/train", payload).then((r) => r.data),
  listModels: (datasetId) =>
    apiClient.get("/api/models", { params: datasetId ? { dataset_id: datasetId } : {} }).then((r) => r.data),
  getModelMetrics: (modelId) => apiClient.get(`/api/models/${modelId}/metrics`).then((r) => r.data),

  // Predictions
  predictSingle: (payload) => apiClient.post("/api/predictions/single", payload).then((r) => r.data),
  predictBatch: (payload) => apiClient.post("/api/predictions/batch", payload).then((r) => r.data),
  getPredictionHistory: (limit = 50) =>
    apiClient.get("/api/predictions/history", { params: { limit } }).then((r) => r.data),
  getPredictionRun: (runId) => apiClient.get(`/api/predictions/${runId}`).then((r) => r.data),
  downloadPredictionCsv: async (runId) => {
    const res = await apiClient.get(`/api/predictions/${runId}/export`, { responseType: "blob" });
    const blobUrl = window.URL.createObjectURL(new Blob([res.data], { type: "text/csv" }));
    const link = document.createElement("a");
    link.href = blobUrl;
    link.setAttribute("download", `prediction_run_${runId}.csv`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(blobUrl);
  },

  // Retention Insights
  getRetentionInsights: (datasetId) =>
    apiClient.get("/api/retention/insights", { params: datasetId ? { dataset_id: datasetId } : {} }).then((r) => r.data),
};
