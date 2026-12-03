import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppProvider } from "./hooks/useAppContext";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { ChurnPredictionPage } from "./pages/ChurnPredictionPage";
import { CustomerAnalyticsPage } from "./pages/CustomerAnalyticsPage";
import { CustomersPage } from "./pages/CustomersPage";
import { DataUploadPage } from "./pages/DataUploadPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PredictionHistoryPage } from "./pages/PredictionHistoryPage";
import { RetentionInsightsPage } from "./pages/RetentionInsightsPage";
import { RiskAnalysisPage } from "./pages/RiskAnalysisPage";
import { SettingsPage } from "./pages/SettingsPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<DashboardLayout />}>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/customers" element={<CustomersPage />} />
        <Route path="/upload" element={<DataUploadPage />} />
        <Route path="/analytics" element={<CustomerAnalyticsPage />} />
        <Route path="/prediction" element={<ChurnPredictionPage />} />
        <Route path="/risk" element={<RiskAnalysisPage />} />
        <Route path="/retention" element={<RetentionInsightsPage />} />
        <Route path="/history" element={<PredictionHistoryPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppProvider>
        <AppRoutes />
      </AppProvider>
    </BrowserRouter>
  );
}
