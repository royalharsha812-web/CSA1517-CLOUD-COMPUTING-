"""Dashboard KPI and interactive customer analytics service calculated strictly from loaded data."""

from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional

from app.database.base import DataRepository


class AnalyticsService:
    """Computes summary KPIs and conditional analytics charts from repository records."""

    def __init__(self, repo: DataRepository) -> None:
        self.repo = repo

    def _resolve_active_dataset(self, owner_user_id: str, dataset_id: Optional[str]) -> Optional[Dict[str, Any]]:
        if dataset_id:
            return self.repo.get_dataset(owner_user_id, dataset_id)
        datasets = self.repo.list_datasets(owner_user_id)
        return datasets[0] if datasets else None

    def get_dashboard_summary(self, owner_user_id: str, dataset_id: Optional[str] = None) -> Dict[str, Any]:
        dataset = self._resolve_active_dataset(owner_user_id, dataset_id)
        if not dataset:
            return {
                "has_data": False,
                "dataset_id": None,
                "dataset_name": None,
                "dataset_status": None,
                "is_demo": False,
                "last_updated": None,
                "kpis": {
                    "total_customers": 0,
                    "active_customers": 0,
                    "churned_customers": 0,
                    "churn_rate_pct": None,
                    "high_risk_customers": 0,
                    "avg_tenure_months": None,
                    "avg_monthly_charges": None,
                },
                "churn_distribution": [],
                "risk_distribution": [],
                "segment_distribution": [],
                "recent_predictions": self.repo.list_prediction_runs(owner_user_id, limit=5),
                "high_risk_preview": [],
            }

        customers = self.repo.get_all_customers_for_dataset(owner_user_id, dataset["id"])
        total = len(customers)
        labelled = [c for c in customers if c.get("churn_label") is not None]
        churned = sum(1 for c in labelled if c.get("churn_label") == 1)
        active = sum(1 for c in labelled if c.get("churn_label") == 0)
        churn_rate = round((churned / len(labelled)) * 100.0, 2) if labelled else None

        risk_counts = Counter(c.get("risk_level") for c in customers if c.get("risk_level"))
        high_risk_count = risk_counts.get("High", 0)

        tenures = [c["tenure_months"] for c in customers if c.get("tenure_months") is not None]
        avg_tenure = round(sum(tenures) / len(tenures), 1) if tenures else None

        charges = [c["monthly_charges"] for c in customers if c.get("monthly_charges") is not None]
        avg_charges = round(sum(charges) / len(charges), 2) if charges else None

        churn_dist = []
        if labelled:
            churn_dist = [
                {"name": "Retained", "count": active, "fill": "#4f46e5"},
                {"name": "Churned", "count": churned, "fill": "#e11d48"},
            ]

        risk_dist = []
        if risk_counts:
            risk_dist = [
                {"name": "Low Risk", "count": risk_counts.get("Low", 0), "fill": "#10b981"},
                {"name": "Medium Risk", "count": risk_counts.get("Medium", 0), "fill": "#f59e0b"},
                {"name": "High Risk", "count": risk_counts.get("High", 0), "fill": "#e11d48"},
            ]

        seg_counts = Counter(c.get("segment") or "Unspecified" for c in customers)
        segment_dist = [
            {"name": seg, "count": cnt}
            for seg, cnt in seg_counts.most_common(8)
        ]

        high_risk_customers = sorted(
            [c for c in customers if c.get("risk_level") == "High"],
            key=lambda x: x.get("risk_score") or 0.0,
            reverse=True,
        )[:6]

        return {
            "has_data": total > 0,
            "dataset_id": dataset["id"],
            "dataset_name": dataset["name"],
            "dataset_status": dataset["status"],
            "is_demo": bool(dataset.get("is_demo", False)),
            "last_updated": dataset["updated_at"],
            "kpis": {
                "total_customers": total,
                "active_customers": active,
                "churned_customers": churned,
                "churn_rate_pct": churn_rate,
                "high_risk_customers": high_risk_count,
                "avg_tenure_months": avg_tenure,
                "avg_monthly_charges": avg_charges,
            },
            "churn_distribution": churn_dist,
            "risk_distribution": risk_dist,
            "segment_distribution": segment_dist,
            "recent_predictions": self.repo.list_prediction_runs(owner_user_id, limit=5),
            "high_risk_preview": high_risk_customers,
        }

    @staticmethod
    def _group_churn_rate(customers: List[Dict[str, Any]], field: str) -> List[Dict[str, Any]]:
        buckets: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "churned": 0, "retained": 0})
        for c in customers:
            val = c.get(field)
            if val is None or str(val).strip() == "":
                continue
            key = str(val)
            buckets[key]["total"] += 1
            if c.get("churn_label") == 1:
                buckets[key]["churned"] += 1
            elif c.get("churn_label") == 0:
                buckets[key]["retained"] += 1

        result = []
        for name, stats in buckets.items():
            labelled = stats["churned"] + stats["retained"]
            rate = round((stats["churned"] / labelled) * 100.0, 2) if labelled > 0 else None
            result.append(
                {
                    "name": name,
                    "total": stats["total"],
                    "churned": stats["churned"],
                    "retained": stats["retained"],
                    "churn_rate_pct": rate,
                }
            )
        return sorted(result, key=lambda x: x["total"], reverse=True)

    @staticmethod
    def _tenure_band(months: float) -> str:
        if months <= 6:
            return "0-6 mo"
        if months <= 12:
            return "7-12 mo"
        if months <= 24:
            return "13-24 mo"
        if months <= 48:
            return "25-48 mo"
        return "49+ mo"

    def get_analytics(
        self,
        owner_user_id: str,
        dataset_id: Optional[str] = None,
        segment: Optional[str] = None,
        contract_type: Optional[str] = None,
        payment_method: Optional[str] = None,
        risk_level: Optional[str] = None,
    ) -> Dict[str, Any]:
        dataset = self._resolve_active_dataset(owner_user_id, dataset_id)
        if not dataset:
            return {
                "has_data": False,
                "dataset_id": None,
                "dataset_name": None,
                "total_filtered_customers": 0,
                "available_filters": {"segments": [], "contract_types": [], "payment_methods": [], "risk_levels": []},
                "churn_by_contract": [],
                "churn_by_tenure_band": [],
                "churn_by_payment_method": [],
                "customer_by_segment": [],
                "tenure_distribution": [],
                "charges_distribution": [],
                "unavailable_charts": [],
                "target_available": False,
            }

        all_customers = self.repo.get_all_customers_for_dataset(owner_user_id, dataset["id"])
        available_filters = {
            "segments": sorted({str(c["segment"]) for c in all_customers if c.get("segment")}),
            "contract_types": sorted({str(c["contract_type"]) for c in all_customers if c.get("contract_type")}),
            "payment_methods": sorted({str(c["payment_method"]) for c in all_customers if c.get("payment_method")}),
            "risk_levels": sorted({str(c["risk_level"]) for c in all_customers if c.get("risk_level")}),
        }

        filtered = all_customers
        if segment:
            filtered = [c for c in filtered if c.get("segment") == segment]
        if contract_type:
            filtered = [c for c in filtered if c.get("contract_type") == contract_type]
        if payment_method:
            filtered = [c for c in filtered if c.get("payment_method") == payment_method]
        if risk_level:
            filtered = [c for c in filtered if c.get("risk_level") == risk_level]

        target_available = any(c.get("churn_label") is not None for c in filtered)
        unavailable = []

        # 1. Churn by contract
        has_contract = any(c.get("contract_type") for c in filtered)
        churn_by_contract = self._group_churn_rate(filtered, "contract_type") if (has_contract and target_available) else []
        if not has_contract:
            unavailable.append({"chart_id": "churn_by_contract", "title": "Churn Rate by Contract Type", "reason": "No contract_type column is mapped in the current dataset."})
        elif not target_available:
            unavailable.append({"chart_id": "churn_by_contract", "title": "Churn Rate by Contract Type", "reason": "No binary churn target column is mapped in the current dataset."})

        # 2. Churn by tenure bands
        has_tenure = any(c.get("tenure_months") is not None for c in filtered)
        churn_by_tenure_band = []
        tenure_dist = []
        if has_tenure:
            band_order = ["0-6 mo", "7-12 mo", "13-24 mo", "25-48 mo", "49+ mo"]
            band_stats: Dict[str, Dict[str, int]] = {b: {"total": 0, "churned": 0, "retained": 0} for b in band_order}
            for c in filtered:
                t = c.get("tenure_months")
                if t is None:
                    continue
                b = self._tenure_band(float(t))
                band_stats[b]["total"] += 1
                if c.get("churn_label") == 1:
                    band_stats[b]["churned"] += 1
                elif c.get("churn_label") == 0:
                    band_stats[b]["retained"] += 1
            for b in band_order:
                s = band_stats[b]
                if s["total"] == 0:
                    continue
                tenure_dist.append({"band": b, "customers": s["total"]})
                if target_available:
                    labelled = s["churned"] + s["retained"]
                    rate = round((s["churned"] / labelled) * 100.0, 2) if labelled > 0 else 0.0
                    churn_by_tenure_band.append({"name": b, "total": s["total"], "churned": s["churned"], "churn_rate_pct": rate})
        else:
            unavailable.append({"chart_id": "tenure_charts", "title": "Tenure Distribution & Churn by Tenure Band", "reason": "No tenure column is mapped in the current dataset."})

        # 3. Churn by payment method
        has_payment = any(c.get("payment_method") for c in filtered)
        churn_by_payment = self._group_churn_rate(filtered, "payment_method") if (has_payment and target_available) else []
        if not has_payment:
            unavailable.append({"chart_id": "churn_by_payment", "title": "Churn Rate by Payment Method", "reason": "No payment_method column is mapped in the current dataset."})
        elif not target_available:
            unavailable.append({"chart_id": "churn_by_payment", "title": "Churn Rate by Payment Method", "reason": "No binary churn target column is mapped in the current dataset."})

        # 4. Customer distribution by segment
        has_segment = any(c.get("segment") for c in filtered)
        customer_by_segment = self._group_churn_rate(filtered, "segment") if has_segment else []
        if not has_segment:
            unavailable.append({"chart_id": "customer_by_segment", "title": "Customer Distribution by Segment", "reason": "No segment/plan column is mapped in the current dataset."})

        # 5. Monthly charges distribution
        charges_vals = [float(c["monthly_charges"]) for c in filtered if c.get("monthly_charges") is not None]
        charges_dist = []
        if charges_vals:
            min_c, max_c = min(charges_vals), max(charges_vals)
            step = max((max_c - min_c) / 5.0, 10.0)
            for i in range(5):
                lo = min_c + i * step
                hi = lo + step
                cnt = sum(1 for v in charges_vals if (lo <= v < hi) or (i == 4 and lo <= v <= hi + 0.01))
                charges_dist.append({"range": f"${lo:.0f}-${hi:.0f}", "customers": cnt})
        else:
            unavailable.append({"chart_id": "charges_distribution", "title": "Monthly Charges Distribution", "reason": "No monthly_charges column is mapped in the current dataset."})

        return {
            "has_data": len(all_customers) > 0,
            "dataset_id": dataset["id"],
            "dataset_name": dataset["name"],
            "total_filtered_customers": len(filtered),
            "available_filters": available_filters,
            "churn_by_contract": churn_by_contract,
            "churn_by_tenure_band": churn_by_tenure_band,
            "churn_by_payment_method": churn_by_payment,
            "customer_by_segment": customer_by_segment,
            "tenure_distribution": tenure_dist,
            "charges_distribution": charges_dist,
            "unavailable_charts": unavailable,
            "target_available": target_available,
        }

