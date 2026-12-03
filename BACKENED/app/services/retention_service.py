"""Rule-based retention insights service clearly separated from ML predictions."""

from typing import Any, Dict, List, Optional

from app.database.base import DataRepository

RETENTION_DISCLAIMER = (
    "These recommendations are rule-based operational heuristics derived from customer attributes "
    "(separate from machine-learning churn probability scores). They support account outreach planning "
    "and do not guarantee churn prevention."
)


class RetentionService:
    """Generates practical, data-aware retention suggestions."""

    def __init__(self, repo: DataRepository) -> None:
        self.repo = repo

    def get_insights(self, owner_user_id: str, dataset_id: Optional[str] = None) -> Dict[str, Any]:
        dataset = self.repo.get_dataset(owner_user_id, dataset_id) if dataset_id else None
        if not dataset:
            datasets = self.repo.list_datasets(owner_user_id)
            dataset = datasets[0] if datasets else None

        if not dataset:
            return {
                "has_data": False,
                "dataset_id": None,
                "dataset_name": None,
                "disclaimer": RETENTION_DISCLAIMER,
                "insights": [],
            }

        customers = self.repo.get_all_customers_for_dataset(owner_user_id, dataset["id"])
        if not customers:
            return {
                "has_data": False,
                "dataset_id": dataset["id"],
                "dataset_name": dataset["name"],
                "disclaimer": RETENTION_DISCLAIMER,
                "insights": [],
            }

        insights: List[Dict[str, Any]] = []

        def _sample(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            return [
                {
                    "id": c["id"],
                    "external_customer_id": c.get("external_customer_id"),
                    "name": c["name"],
                    "risk_level": c.get("risk_level"),
                    "risk_score": c.get("risk_score"),
                    "tenure_months": c.get("tenure_months"),
                    "contract_type": c.get("contract_type"),
                    "support_tickets": c.get("support_tickets"),
                }
                for c in rows[:5]
            ]

        # Rule 1: High-risk ML-scored customers requiring prioritized outreach
        high_risk = [c for c in customers if c.get("risk_level") == "High"]
        if high_risk:
            insights.append(
                {
                    "id": "rule_high_risk_outreach",
                    "rule_name": "Prioritize Personal Follow-Up for High-Risk Accounts",
                    "priority": "High",
                    "category": "Account Outreach",
                    "affected_customer_count": len(high_risk),
                    "sample_customers": _sample(high_risk),
                    "observation": f"{len(high_risk)} customer(s) currently fall in the High estimated churn-risk band.",
                    "recommended_action": (
                        "Assign customer success outreach within 48 hours to review account satisfaction, "
                        "service adoption, and upcoming renewal expectations."
                    ),
                    "source_type": "ML Risk Band + Operational Outreach Rule",
                }
            )

        # Rule 2: Repeated support complaints
        high_tickets = [c for c in customers if (c.get("support_tickets") or 0) >= 3]
        if high_tickets:
            insights.append(
                {
                    "id": "rule_support_friction",
                    "rule_name": "Review Service Issues for Repeated Support Complaints",
                    "priority": "High",
                    "category": "Service Quality",
                    "affected_customer_count": len(high_tickets),
                    "sample_customers": _sample(high_tickets),
                    "observation": f"{len(high_tickets)} customer(s) have logged 3 or more support tickets.",
                    "recommended_action": (
                        "Audit unresolved ticket themes, escalate recurring technical incidents, "
                        "and verify service resolution directly with affected accounts."
                    ),
                    "source_type": "Rule-Based Heuristic",
                }
            )

        # Rule 3: Short tenure + month-to-month / flexible contract
        short_tenure_flexible = [
            c
            for c in customers
            if c.get("tenure_months") is not None
            and float(c["tenure_months"]) <= 12
            and c.get("contract_type")
            and "month" in str(c["contract_type"]).lower()
        ]
        if short_tenure_flexible:
            insights.append(
                {
                    "id": "rule_onboarding_contract",
                    "rule_name": "Review Onboarding & Contract Options for Short-Tenure Accounts",
                    "priority": "Medium",
                    "category": "Contract & Tenure",
                    "affected_customer_count": len(short_tenure_flexible),
                    "sample_customers": _sample(short_tenure_flexible),
                    "observation": (
                        f"{len(short_tenure_flexible)} customer(s) have 12 months or less tenure on a month-to-month contract."
                    ),
                    "recommended_action": (
                        "Strengthen 90-day onboarding check-ins and evaluate whether an annual or multi-month "
                        "value plan aligns better with their usage."
                    ),
                    "source_type": "Rule-Based Heuristic",
                }
            )

        # Rule 4: Payment friction (electronic check / manual invoice)
        payment_friction = [
            c
            for c in customers
            if c.get("payment_method")
            and any(tok in str(c["payment_method"]).lower() for tok in ("electronic check", "mailed", "manual", "invoice"))
        ]
        if payment_friction:
            insights.append(
                {
                    "id": "rule_payment_friction",
                    "rule_name": "Investigate Payment Friction & Billing Reliability",
                    "priority": "Medium",
                    "category": "Billing & Payment",
                    "affected_customer_count": len(payment_friction),
                    "sample_customers": _sample(payment_friction),
                    "observation": (
                        f"{len(payment_friction)} customer(s) use manual or higher-friction payment methods "
                        "(such as electronic check or mailed invoice)."
                    ),
                    "recommended_action": (
                        "Check for failed renewal attempts or billing confusion and offer streamlined "
                        "auto-pay enrollment options."
                    ),
                    "source_type": "Rule-Based Heuristic",
                }
            )

        # Rule 5: High monthly charges relative to dataset median
        charges = sorted(float(c["monthly_charges"]) for c in customers if c.get("monthly_charges") is not None)
        if charges:
            median_charge = charges[len(charges) // 2]
            high_spend_early = [
                c
                for c in customers
                if c.get("monthly_charges") is not None
                and float(c["monthly_charges"]) >= median_charge * 1.25
                and (c.get("tenure_months") is None or float(c["tenure_months"]) <= 18)
            ]
            if high_spend_early:
                insights.append(
                    {
                        "id": "rule_value_alignment",
                        "rule_name": "Conduct Value-Realization Check for High-Spend Newer Accounts",
                        "priority": "Low",
                        "category": "Contract & Tenure",
                        "affected_customer_count": len(high_spend_early),
                        "sample_customers": _sample(high_spend_early),
                        "observation": (
                            f"{len(high_spend_early)} newer customer(s) pay at least 25% above the median monthly charge "
                            f"(${median_charge:.2f})."
                        ),
                        "recommended_action": (
                            "Share a usage and ROI summary to confirm customers are utilizing key features included in their tier."
                        ),
                        "source_type": "Rule-Based Heuristic",
                    }
                )

        self.repo.replace_dataset_retention_insights(owner_user_id, dataset["id"], insights)

        return {
            "has_data": True,
            "dataset_id": dataset["id"],
            "dataset_name": dataset["name"],
            "disclaimer": RETENTION_DISCLAIMER,
            "insights": insights,
        }

