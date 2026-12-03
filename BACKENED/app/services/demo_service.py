"""Reproducible demo dataset generator clearly labelled as demo data."""

import csv
import io
import random
from typing import Dict, Any

from app.schemas.dataset import ColumnMapping
from app.services.dataset_service import DatasetService


def generate_demo_csv_bytes(num_rows: int = 180, seed: int = 42) -> bytes:
    """Create a realistic Telco/SaaS customer dataset with deterministic churn patterns."""
    rng = random.Random(seed)
    segments = ["Fiber Cloud", "Enterprise Suite", "Standard Plan", "Starter Tier"]
    contracts = ["Month-to-month", "One year", "Two year"]
    payments = ["Electronic check", "Bank transfer (automatic)", "Credit card (automatic)", "Mailed check"]
    tech_support_opts = ["Yes", "No"]
    first_names = ["Aarav", "Priya", "Liam", "Maya", "Noah", "Elena", "Rohan", "Sophia", "Ethan", "Neha", "Lucas", "Aria"]
    last_names = ["Sharma", "Patel", "Carter", "Nguyen", "Brooks", "Kim", "Mehta", "Foster", "Rivera", "Nair", "Bennett", "Das"]

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "customerID",
            "customer_name",
            "email",
            "Segment",
            "Contract",
            "tenure",
            "MonthlyCharges",
            "TotalCharges",
            "PaymentMethod",
            "TechSupport",
            "support_tickets",
            "Churn",
        ]
    )

    for i in range(1, num_rows + 1):
        cid = f"DEMO-{1000 + i}"
        name = f"{rng.choice(first_names)} {rng.choice(last_names)}"
        email = f"{name.lower().replace(' ', '.')}.{i}@example-demo.local"
        segment = rng.choices(segments, weights=[0.32, 0.22, 0.30, 0.16])[0]
        contract = rng.choices(contracts, weights=[0.52, 0.26, 0.22])[0]
        tenure = rng.randint(1, 72) if contract != "Two year" else rng.randint(12, 72)

        base_charge = {
            "Enterprise Suite": rng.uniform(85, 125),
            "Fiber Cloud": rng.uniform(68, 105),
            "Standard Plan": rng.uniform(42, 74),
            "Starter Tier": rng.uniform(20, 45),
        }[segment]
        monthly = round(base_charge, 2)
        total = round(monthly * tenure + rng.uniform(-15, 25), 2)
        total = max(monthly, total)

        payment = rng.choices(payments, weights=[0.34, 0.24, 0.26, 0.16])[0]
        tech_support = rng.choice(tech_support_opts)
        tickets = rng.choices([0, 1, 2, 3, 4, 5], weights=[0.35, 0.26, 0.18, 0.11, 0.06, 0.04])[0]

        # Realistic underlying churn risk score (probabilistic)
        logit = -1.7
        if contract == "Month-to-month":
            logit += 1.35
        elif contract == "Two year":
            logit -= 1.15
        if tenure <= 10:
            logit += 0.95
        elif tenure >= 36:
            logit -= 0.85
        if payment == "Electronic check":
            logit += 0.55
        if tech_support == "No":
            logit += 0.40
        logit += 0.32 * tickets
        logit += (monthly - 65.0) * 0.015

        prob = 1.0 / (1.0 + pow(2.718281828, -logit))
        churn = "Yes" if rng.random() < prob else "No"

        writer.writerow(
            [
                cid,
                name,
                email,
                segment,
                contract,
                tenure,
                monthly,
                total,
                payment,
                tech_support,
                tickets,
                churn,
            ]
        )

    return buf.getvalue().encode("utf-8")


def load_demo_dataset(dataset_service: DatasetService, owner_user_id: str) -> Dict[str, Any]:
    """Create and validate a clearly labelled demo dataset separate from user uploads."""
    csv_bytes = generate_demo_csv_bytes()
    ds = dataset_service.upload_csv(
        owner_user_id=owner_user_id,
        filename="demo_saas_telco_customers.csv",
        content=csv_bytes,
        dataset_name="Demo Dataset - SaaS & Telco Churn (180 rows)",
        is_demo=True,
    )
    mapping = ColumnMapping(
        target_column="Churn",
        customer_id_column="customerID",
        name_column="customer_name",
        email_column="email",
        segment_column="Segment",
        contract_column="Contract",
        tenure_column="tenure",
        monthly_charges_column="MonthlyCharges",
        total_charges_column="TotalCharges",
        payment_method_column="PaymentMethod",
        support_tickets_column="support_tickets",
        feature_columns=[
            "Segment",
            "Contract",
            "tenure",
            "MonthlyCharges",
            "TotalCharges",
            "PaymentMethod",
            "TechSupport",
            "support_tickets",
        ],
    )
    return dataset_service.validate_and_sync(owner_user_id, ds["id"], mapping, sync_customers=True)

