import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AppProvider } from "../hooks/useAppContext";
import { api } from "../services/api";

vi.mock("../services/api", () => ({
  extractErrorMessage: (e) => e?.message || "Error",
  api: {
    listDatasets: vi.fn().mockResolvedValue([]),
    getSettingsStatus: vi.fn().mockResolvedValue({
      app_name: "ClientPulse Analytics",
      storage_provider: "local",
      data_provider: "postgresql",
      auth_mode: "none",
      risk_threshold_low: 0.3,
      risk_threshold_high: 0.65,
      user_profile: { display_name: "Workspace Analyst", email: "analyst@clientpulse.local" },
      guidance: ["PostgreSQL primary database"],
    }),
    getDashboardSummary: vi.fn().mockResolvedValue({
      has_data: false,
      kpis: { total_customers: 0 },
      churn_distribution: [],
      risk_distribution: [],
      segment_distribution: [],
      recent_predictions: [],
      high_risk_preview: [],
    }),
    getHealth: vi.fn().mockResolvedValue({ status: "healthy" }),
    loadDemoDataset: vi.fn(),
  },
}));

describe("ClientPulse Analytics Frontend", () => {
  it("renders sidebar navigation links and empty state on Overview directly without login", async () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <AppProvider>
          <AppRoutes />
        </AppProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Welcome to ClientPulse Analytics")).toBeInTheDocument();
    });

    expect(screen.getByText("Workspace Analyst")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Customer Management/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Data Upload/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Customer Analytics/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Churn Prediction/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Risk Analysis/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Retention Insights/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Prediction History/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Settings/i })).toBeInTheDocument();
    expect(api.getDashboardSummary).toHaveBeenCalled();
  });
});
