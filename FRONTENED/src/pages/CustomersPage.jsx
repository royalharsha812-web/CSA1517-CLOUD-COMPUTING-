import { useCallback, useEffect, useState } from "react";
import { Edit2, Eye, Plus, Search, Trash2, X } from "lucide-react";
import { AlertBanner, LoadingState } from "../components/AlertBanner";
import { EmptyState } from "../components/EmptyState";
import { RiskBadge, StatusBadge } from "../components/StatusBadge";
import { useAppContext } from "../hooks/useAppContext";
import { api, extractErrorMessage } from "../services/api";
import { formatCurrency } from "../utils/formatters";

const INITIAL_FORM = {
  name: "",
  external_customer_id: "",
  email: "",
  segment: "Standard Plan",
  contract_type: "Month-to-month",
  tenure_months: "",
  monthly_charges: "",
  total_charges: "",
  payment_method: "Credit card (automatic)",
  support_tickets: "0",
  churn_label: "",
};

export function CustomersPage() {
  const { activeDatasetId, loadDemoData, demoLoading, pushNotification } = useAppContext();
  const [customers, setCustomers] = useState([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [churnFilter, setChurnFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortOrder, setSortOrder] = useState("desc");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedCustomer, setSelectedCustomer] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(INITIAL_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const fetchCustomers = useCallback(async () => {
    if (!activeDatasetId) {
      setCustomers([]);
      setTotal(0);
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await api.listCustomers({
        dataset_id: activeDatasetId,
        search: search || undefined,
        churn_status: churnFilter || undefined,
        risk_level: riskFilter || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: 15,
      });
      setCustomers(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [activeDatasetId, search, churnFilter, riskFilter, sortBy, sortOrder, page]);

  useEffect(() => {
    fetchCustomers();
  }, [fetchCustomers]);

  const openCreateModal = () => {
    setEditingId(null);
    setForm(INITIAL_FORM);
    setFormError("");
    setModalOpen(true);
  };

  const openEditModal = (cust) => {
    setEditingId(cust.id);
    setForm({
      name: cust.name || "",
      external_customer_id: cust.external_customer_id || "",
      email: cust.email || "",
      segment: cust.segment || "",
      contract_type: cust.contract_type || "",
      tenure_months: cust.tenure_months ?? "",
      monthly_charges: cust.monthly_charges ?? "",
      total_charges: cust.total_charges ?? "",
      payment_method: cust.payment_method || "",
      support_tickets: cust.support_tickets ?? "0",
      churn_label: cust.churn_label !== null && cust.churn_label !== undefined ? String(cust.churn_label) : "",
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!form.name.trim()) {
      setFormError("Customer name is required.");
      return;
    }
    setSaving(true);
    setFormError("");
    try {
      const payload = {
        dataset_id: activeDatasetId,
        name: form.name.trim(),
        external_customer_id: form.external_customer_id.trim() || null,
        email: form.email.trim() || null,
        segment: form.segment.trim() || null,
        contract_type: form.contract_type.trim() || null,
        tenure_months: form.tenure_months !== "" ? Number(form.tenure_months) : null,
        monthly_charges: form.monthly_charges !== "" ? Number(form.monthly_charges) : null,
        total_charges: form.total_charges !== "" ? Number(form.total_charges) : null,
        payment_method: form.payment_method.trim() || null,
        support_tickets: form.support_tickets !== "" ? parseInt(form.support_tickets, 10) : 0,
        churn_label: form.churn_label !== "" ? parseInt(form.churn_label, 10) : null,
      };
      if (editingId) {
        await api.updateCustomer(editingId, payload);
        pushNotification("Customer Updated", `Updated record for ${payload.name}.`, "success");
      } else {
        await api.createCustomer(payload);
        pushNotification("Customer Created", `Added ${payload.name} to the active dataset.`, "success");
      }
      setModalOpen(false);
      await fetchCustomers();
    } catch (err) {
      setFormError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (cust) => {
    if (!window.confirm(`Delete customer "${cust.name}"? This cannot be undone.`)) return;
    try {
      await api.deleteCustomer(cust.id);
      pushNotification("Customer Deleted", `Removed ${cust.name}.`, "info");
      if (selectedCustomer?.id === cust.id) setSelectedCustomer(null);
      await fetchCustomers();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (!activeDatasetId && !loading) {
    return (
      <EmptyState
        title="No customer dataset selected"
        description="Upload a CSV dataset or load the demo dataset to browse and manage customer accounts."
        onLoadDemo={loadDemoData}
        demoLoading={demoLoading}
      />
    );
  }

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1">
          <div className="relative min-w-[220px] flex-1 max-w-xs">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search name, ID, segment..."
              className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <select
            value={churnFilter}
            onChange={(e) => {
              setChurnFilter(e.target.value);
              setPage(1);
            }}
            className="text-sm border border-slate-300 rounded-lg px-3 py-2 bg-white text-slate-700"
          >
            <option value="">All Churn Statuses</option>
            <option value="active">Active / Retained</option>
            <option value="churned">Churned</option>
            <option value="unknown">Unlabelled</option>
          </select>
          <select
            value={riskFilter}
            onChange={(e) => {
              setRiskFilter(e.target.value);
              setPage(1);
            }}
            className="text-sm border border-slate-300 rounded-lg px-3 py-2 bg-white text-slate-700"
          >
            <option value="">All Risk Levels</option>
            <option value="High">High Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="Low">Low Risk</option>
          </select>
          <select
            value={`${sortBy}:${sortOrder}`}
            onChange={(e) => {
              const [col, ord] = e.target.value.split(":");
              setSortBy(col);
              setSortOrder(ord);
            }}
            className="text-sm border border-slate-300 rounded-lg px-3 py-2 bg-white text-slate-700"
          >
            <option value="created_at:desc">Sort: Newest</option>
            <option value="risk_score:desc">Sort: Highest Risk</option>
            <option value="tenure_months:asc">Sort: Shortest Tenure</option>
            <option value="monthly_charges:desc">Sort: Highest Charges</option>
            <option value="name:asc">Sort: Name A-Z</option>
          </select>
        </div>

        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 transition-colors cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          Add Customer
        </button>
      </div>

      {error && <AlertBanner type="error" title="Error loading customers" message={error} />}

      {loading ? (
        <LoadingState label="Loading customer records..." />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs text-slate-600 uppercase">
                <tr>
                  <th className="py-3 px-4 font-medium">Customer</th>
                  <th className="py-3 px-4 font-medium">Segment</th>
                  <th className="py-3 px-4 font-medium">Contract</th>
                  <th className="py-3 px-4 font-medium">Tenure</th>
                  <th className="py-3 px-4 font-medium">Monthly</th>
                  <th className="py-3 px-4 font-medium">Status</th>
                  <th className="py-3 px-4 font-medium">Est. Risk</th>
                  <th className="py-3 px-4 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {customers.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-10 text-center text-sm text-slate-500">
                      No customers match your current filters.
                    </td>
                  </tr>
                ) : (
                  customers.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50/70">
                      <td className="py-3 px-4">
                        <p className="font-medium text-slate-900">{c.name}</p>
                        <p className="text-xs text-slate-500">{c.external_customer_id || c.id}</p>
                      </td>
                      <td className="py-3 px-4 text-slate-700">{c.segment || "—"}</td>
                      <td className="py-3 px-4 text-slate-700">{c.contract_type || "—"}</td>
                      <td className="py-3 px-4 text-slate-700">
                        {c.tenure_months !== null && c.tenure_months !== undefined ? `${c.tenure_months} mo` : "—"}
                      </td>
                      <td className="py-3 px-4 text-slate-700">{formatCurrency(c.monthly_charges)}</td>
                      <td className="py-3 px-4">
                        {c.churn_label === 1 ? (
                          <StatusBadge label="Churned" variant="high" />
                        ) : c.churn_label === 0 ? (
                          <StatusBadge label="Retained" variant="success" />
                        ) : (
                          <StatusBadge label="Unlabelled" variant="neutral" />
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <RiskBadge level={c.risk_level} />
                          {c.risk_score !== null && c.risk_score !== undefined && (
                            <span className="text-xs text-slate-500">{(c.risk_score * 100).toFixed(0)}%</span>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="inline-flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => setSelectedCustomer(c)}
                            className="p-1.5 rounded-lg text-slate-500 hover:text-indigo-600 hover:bg-indigo-50 cursor-pointer"
                            title="View Details"
                          >
                            <Eye className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => openEditModal(c)}
                            className="p-1.5 rounded-lg text-slate-500 hover:text-indigo-600 hover:bg-indigo-50 cursor-pointer"
                            title="Edit Customer"
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDelete(c)}
                            className="p-1.5 rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 cursor-pointer"
                            title="Delete Customer"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="px-4 py-3 border-t border-slate-200 flex items-center justify-between text-xs text-slate-600">
            <span>
              Showing {customers.length} of {total} customer(s)
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white disabled:opacity-50 cursor-pointer"
              >
                Previous
              </button>
              <span>
                Page {page} of {Math.max(totalPages, 1)}
              </span>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white disabled:opacity-50 cursor-pointer"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Detail Modal */}
      {selectedCustomer && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl border border-slate-200 max-w-xl w-full p-6 shadow-xl max-h-[85vh] overflow-y-auto">
            <div className="flex items-start justify-between gap-4 pb-3 border-b border-slate-200">
              <div>
                <h3 className="text-base font-semibold text-slate-900">{selectedCustomer.name}</h3>
                <p className="text-xs text-slate-500">{selectedCustomer.external_customer_id || selectedCustomer.id}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedCustomer(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3 mt-4 text-xs">
              <div className="p-3 rounded-lg bg-slate-50">
                <span className="text-slate-500">Segment</span>
                <p className="font-medium text-slate-900 mt-0.5">{selectedCustomer.segment || "—"}</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50">
                <span className="text-slate-500">Contract Type</span>
                <p className="font-medium text-slate-900 mt-0.5">{selectedCustomer.contract_type || "—"}</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50">
                <span className="text-slate-500">Tenure</span>
                <p className="font-medium text-slate-900 mt-0.5">
                  {selectedCustomer.tenure_months !== null ? `${selectedCustomer.tenure_months} months` : "—"}
                </p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50">
                <span className="text-slate-500">Monthly / Total Charges</span>
                <p className="font-medium text-slate-900 mt-0.5">
                  {formatCurrency(selectedCustomer.monthly_charges)} / {formatCurrency(selectedCustomer.total_charges)}
                </p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50">
                <span className="text-slate-500">Payment Method</span>
                <p className="font-medium text-slate-900 mt-0.5">{selectedCustomer.payment_method || "—"}</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50">
                <span className="text-slate-500">Support Tickets</span>
                <p className="font-medium text-slate-900 mt-0.5">{selectedCustomer.support_tickets ?? 0}</p>
              </div>
            </div>
            {selectedCustomer.attributes && Object.keys(selectedCustomer.attributes).length > 0 && (
              <div className="mt-4">
                <p className="text-xs font-semibold text-slate-700 mb-2">Dataset Attributes (Sensitive fields masked if none)</p>
                <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 grid grid-cols-2 gap-2 text-xs">
                  {Object.entries(selectedCustomer.attributes)
                    .filter(([k]) => !k.toLowerCase().includes("email"))
                    .map(([k, v]) => (
                      <div key={k} className="truncate">
                        <span className="text-slate-500">{k}: </span>
                        <span className="font-medium text-slate-800">{v ?? "—"}</span>
                      </div>
                    ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Create / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl border border-slate-200 max-w-lg w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <h3 className="text-base font-semibold text-slate-900">
                {editingId ? "Edit Customer Record" : "Add New Customer"}
              </h3>
              <button type="button" onClick={() => setModalOpen(false)} className="p-1 text-slate-400 hover:text-slate-600">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleSave} className="mt-4 space-y-3 text-sm">
              {formError && <AlertBanner type="error" message={formError} />}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Customer Name *</label>
                  <input
                    required
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">External ID</label>
                  <input
                    value={form.external_customer_id}
                    onChange={(e) => setForm({ ...form, external_customer_id: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Segment / Plan</label>
                  <input
                    value={form.segment}
                    onChange={(e) => setForm({ ...form, segment: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Contract Type</label>
                  <input
                    value={form.contract_type}
                    onChange={(e) => setForm({ ...form, contract_type: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Tenure (Months)</label>
                  <input
                    type="number"
                    min="0"
                    step="1"
                    value={form.tenure_months}
                    onChange={(e) => setForm({ ...form, tenure_months: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Monthly Charges ($)</label>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={form.monthly_charges}
                    onChange={(e) => setForm({ ...form, monthly_charges: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Total Charges ($)</label>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={form.total_charges}
                    onChange={(e) => setForm({ ...form, total_charges: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Support Tickets</label>
                  <input
                    type="number"
                    min="0"
                    value={form.support_tickets}
                    onChange={(e) => setForm({ ...form, support_tickets: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Payment Method</label>
                  <input
                    value={form.payment_method}
                    onChange={(e) => setForm({ ...form, payment_method: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Churn Label</label>
                  <select
                    value={form.churn_label}
                    onChange={(e) => setForm({ ...form, churn_label: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="">Unlabelled</option>
                    <option value="0">Retained (0)</option>
                    <option value="1">Churned (1)</option>
                  </select>
                </div>
              </div>
              <div className="pt-3 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-700 disabled:opacity-60"
                >
                  {saving ? "Saving..." : editingId ? "Save Changes" : "Create Customer"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

