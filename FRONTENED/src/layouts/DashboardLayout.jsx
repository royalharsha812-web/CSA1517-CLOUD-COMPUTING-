import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bell,
  BrainCircuit,
  ChevronLeft,
  ChevronRight,
  Database,
  History,
  LayoutDashboard,
  Lightbulb,
  Menu,
  Settings,
  ShieldAlert,
  UploadCloud,
  Users,
  X,
} from "lucide-react";
import { useAppContext } from "../hooks/useAppContext";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard, desc: "Executive churn summary and active dataset health" },
  { to: "/customers", label: "Customer Management", icon: Users, desc: "Search, filter, inspect, and manage customer accounts" },
  { to: "/upload", label: "Data Upload", icon: UploadCloud, desc: "Upload CSV datasets, validate schema, and map features" },
  { to: "/analytics", label: "Customer Analytics", icon: BarChart3, desc: "Explore churn drivers, segments, and distributions" },
  { to: "/prediction", label: "Churn Prediction", icon: BrainCircuit, desc: "Train ML models and run single or batch churn scoring" },
  { to: "/risk", label: "Risk Analysis", icon: ShieldAlert, desc: "Review high-risk customer tiers and contributing factors" },
  { to: "/retention", label: "Retention Insights", icon: Lightbulb, desc: "Rule-based outreach suggestions from customer attributes" },
  { to: "/history", label: "Prediction History", icon: History, desc: "Audit past prediction runs and export results to CSV" },
  { to: "/settings", label: "Settings", icon: Settings, desc: "Runtime environment, cloud providers, and risk thresholds" },
];

export function DashboardLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const location = useLocation();
  const {
    datasets,
    activeDatasetId,
    setActiveDatasetId,
    settingsStatus,
    notifications,
    markAllNotificationsRead,
  } = useAppContext();

  const currentMeta = NAV_ITEMS.find((item) => item.to === location.pathname) || NAV_ITEMS[0];
  const unreadCount = notifications.filter((n) => !n.read).length;

  const SidebarContent = ({ isMobile = false }) => (
    <div className="flex flex-col h-full bg-white border-r border-slate-200">
      <div className="h-16 px-4 flex items-center justify-between border-b border-slate-200 shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center shrink-0">
            <Activity className="w-4 h-4" />
          </div>
          {(!collapsed || isMobile) && (
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-900 truncate">ClientPulse</p>
              <p className="text-[11px] text-slate-500 truncate">Analytics</p>
            </div>
          )}
        </div>
        {isMobile ? (
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100"
            aria-label="Close navigation menu"
          >
            <X className="w-5 h-5" />
          </button>
        ) : (
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 cursor-pointer"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        )}
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={() => isMobile && setMobileOpen(false)}
              title={collapsed && !isMobile ? item.label : undefined}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              {(!collapsed || isMobile) && <span className="truncate">{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      {(!collapsed || isMobile) && (
        <div className="p-3 m-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-600">
          <div className="flex items-center gap-1.5 font-medium text-slate-800">
            <Database className="w-3.5 h-3.5 text-indigo-600" />
            <span>PostgreSQL</span>
          </div>
          <p className="mt-1 text-[11px] text-slate-500">
            {settingsStatus?.storage_provider === "gcs"
              ? "GCS object store"
              : "Local file storage"}
          </p>
        </div>
      )}
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Desktop Sidebar */}
      <aside className={`hidden lg:block shrink-0 transition-all duration-200 ${collapsed ? "w-16" : "w-64"}`}>
        <div className="sticky top-0 h-screen">
          <SidebarContent />
        </div>
      </aside>

      {/* Mobile Sidebar Overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileOpen(false)} />
          <div className="relative w-64 max-w-[80vw] h-full z-50">
            <SidebarContent isMobile />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-white/95 backdrop-blur border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-base sm:text-lg font-semibold text-slate-900 truncate">{currentMeta.label}</h1>
              <p className="hidden sm:block text-xs text-slate-500 truncate">{currentMeta.desc}</p>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            {/* Active Dataset Switcher */}
            {datasets.length > 0 && (
              <div className="hidden md:flex items-center gap-2">
                <label htmlFor="active-dataset-select" className="text-xs text-slate-500">
                  Dataset:
                </label>
                <select
                  id="active-dataset-select"
                  value={activeDatasetId || ""}
                  onChange={(e) => setActiveDatasetId(e.target.value)}
                  className="text-xs font-medium bg-slate-50 border border-slate-300 rounded-lg px-2.5 py-1.5 text-slate-700 max-w-[230px] focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  {datasets.map((ds) => (
                    <option key={ds.id} value={ds.id}>
                      {ds.is_demo ? `[DEMO] ${ds.name}` : ds.name} ({ds.row_count})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setNotifOpen((o) => !o);
                  if (!notifOpen) markAllNotificationsRead();
                }}
                className="relative p-2 rounded-lg text-slate-500 hover:text-slate-800 hover:bg-slate-100 cursor-pointer"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-indigo-600" />
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 bg-white rounded-xl border border-slate-200 shadow-lg p-3 z-30">
                  <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                    <span className="text-xs font-semibold text-slate-800">Activity Notifications</span>
                    <button
                      type="button"
                      onClick={() => setNotifOpen(false)}
                      className="text-xs text-slate-400 hover:text-slate-600"
                    >
                      Close
                    </button>
                  </div>
                  <div className="mt-2 max-h-64 overflow-y-auto space-y-2">
                    {notifications.length === 0 ? (
                      <p className="text-xs text-slate-500 py-4 text-center">No recent notifications.</p>
                    ) : (
                      notifications.map((n) => (
                        <div key={n.id} className="p-2 rounded-lg bg-slate-50 border border-slate-100 text-xs">
                          <p className="font-medium text-slate-800">{n.title}</p>
                          <p className="text-slate-600 mt-0.5">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Workspace Profile */}
            <div className="flex items-center gap-2.5 pl-2 border-l border-slate-200">
              <div className="w-8 h-8 rounded-full bg-indigo-100 text-indigo-700 font-semibold text-xs flex items-center justify-center">
                {settingsStatus?.user_profile?.display_name?.slice(0, 2)?.toUpperCase() || "CP"}
              </div>
              <div className="hidden sm:block text-left">
                <p className="text-xs font-medium text-slate-800 leading-tight">
                  {settingsStatus?.user_profile?.display_name || "Workspace Analyst"}
                </p>
                <p className="text-[11px] text-slate-500 leading-tight">
                  ClientPulse Workspace
                </p>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

