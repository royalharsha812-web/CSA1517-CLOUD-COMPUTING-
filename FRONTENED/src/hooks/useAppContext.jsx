import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, extractErrorMessage } from "../services/api";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [datasets, setDatasets] = useState([]);
  const [activeDatasetId, setActiveDatasetId] = useState(null);
  const [settingsStatus, setSettingsStatus] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [loadingGlobal, setLoadingGlobal] = useState(true);
  const [demoLoading, setDemoLoading] = useState(false);

  const pushNotification = useCallback((title, message, type = "info") => {
    setNotifications((prev) => [
      {
        id: `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
        title,
        message,
        type,
        timestamp: new Date().toISOString(),
        read: false,
      },
      ...prev.slice(0, 14),
    ]);
  }, []);

  const markAllNotificationsRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, []);

  const refreshGlobal = useCallback(async (preferredDatasetId = null) => {
    try {
      const [dsList, statusData] = await Promise.all([
        api.listDatasets(),
        api.getSettingsStatus().catch(() => null),
      ]);
      setDatasets(dsList);
      if (statusData) setSettingsStatus(statusData);

      setActiveDatasetId((current) => {
        if (preferredDatasetId && dsList.some((d) => d.id === preferredDatasetId)) {
          return preferredDatasetId;
        }
        if (current && dsList.some((d) => d.id === current)) {
          return current;
        }
        return dsList.length > 0 ? dsList[0].id : null;
      });
    } catch (err) {
      pushNotification("API Connection Issue", extractErrorMessage(err), "error");
    } finally {
      setLoadingGlobal(false);
    }
  }, [pushNotification]);

  useEffect(() => {
    refreshGlobal();
  }, [refreshGlobal]);

  const loadDemoData = useCallback(async () => {
    setDemoLoading(true);
    try {
      const ds = await api.loadDemoDataset();
      await refreshGlobal(ds.id);
      pushNotification(
        "Demo Dataset Loaded",
        `Loaded "${ds.name}" (${ds.row_count} records). Clearly tagged as demo data.`,
        "success"
      );
      return ds;
    } catch (err) {
      pushNotification("Demo Load Failed", extractErrorMessage(err), "error");
      throw err;
    } finally {
      setDemoLoading(false);
    }
  }, [pushNotification, refreshGlobal]);

  const activeDataset = datasets.find((d) => d.id === activeDatasetId) || null;

  return (
    <AppContext.Provider
      value={{
        datasets,
        activeDatasetId,
        activeDataset,
        setActiveDatasetId,
        settingsStatus,
        notifications,
        pushNotification,
        markAllNotificationsRead,
        refreshGlobal,
        loadDemoData,
        loadingGlobal,
        demoLoading,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useAppContext() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useAppContext must be used inside AppProvider");
  return ctx;
}
