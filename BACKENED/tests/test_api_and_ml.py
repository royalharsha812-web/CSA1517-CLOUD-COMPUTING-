"""End-to-end API, CSV validation, ML pipeline, prediction, and error-handling tests."""

from app.ml.pipeline import classify_risk
from app.services.demo_service import generate_demo_csv_bytes


def test_health_and_empty_state(client):
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json()["status"] == "running"

    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["storage_provider"] == "local"
    assert body["data_provider"] == "postgresql"
    assert body["auth_mode"] == "none"

    dash = client.get("/api/dashboard/summary")
    assert dash.status_code == 200
    assert dash.json()["has_data"] is False
    assert dash.json()["kpis"]["total_customers"] == 0

    custs = client.get("/api/customers")
    assert custs.status_code == 200
    assert custs.json()["total"] == 0


def test_invalid_uploads_and_path_traversal_sanitization(client):
    # Non-CSV extension
    r1 = client.post(
        "/api/datasets/upload",
        files={"file": ("payload.txt", b"a,b\n1,2\n", "text/plain")},
    )
    assert r1.status_code == 422

    # Empty CSV
    r2 = client.post(
        "/api/datasets/upload",
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert r2.status_code == 422

    # Path traversal attempt in filename should be safely sanitized
    r3 = client.post(
        "/api/datasets/upload",
        files={"file": ("../../etc/passwd.csv", b"customerID,Churn\nC1,Yes\nC2,No\n", "text/csv")},
    )
    assert r3.status_code == 201
    data = r3.json()
    assert ".." not in data["storage_path"]
    assert "/" not in data["original_filename"]
    assert "\\" not in data["original_filename"]


def test_csv_with_missing_values_analytics_only_blocks_training(client):
    csv_text = (
        "customer_id,name,Segment,tenure,MonthlyCharges,TotalCharges\n"
        "C001,Alice,Pro,12,55.5,666.0\n"
        "C002,Bob,Basic,,30.0, \n"
        "C003,Cara,Pro,24,60.0,1440.0\n"
    ).encode("utf-8")

    up = client.post(
        "/api/datasets/upload",
        files={"file": ("unlabelled.csv", csv_text, "text/csv")},
    )
    assert up.status_code == 201
    ds = up.json()

    val = client.post(
        f"/api/datasets/{ds['id']}/validate",
        json={
            "mapping": {
                "target_column": None,
                "customer_id_column": "customer_id",
                "name_column": "name",
                "segment_column": "Segment",
                "tenure_column": "tenure",
                "monthly_charges_column": "MonthlyCharges",
                "total_charges_column": "TotalCharges",
                "feature_columns": ["Segment", "tenure", "MonthlyCharges", "TotalCharges"],
            },
            "sync_customers": True,
        },
    )
    assert val.status_code == 200
    vbody = val.json()
    assert vbody["status"] == "analytics_only"
    assert vbody["validation_report"]["training_eligible"] is False

    # Analytics works without target
    ana = client.get(f"/api/analytics/overview?dataset_id={ds['id']}")
    assert ana.status_code == 200
    assert ana.json()["has_data"] is True
    assert ana.json()["target_available"] is False

    # Supervised training must fail cleanly
    trn = client.post(
        "/api/models/train",
        json={"dataset_id": ds["id"], "algorithm": "logistic_regression"},
    )
    assert trn.status_code == 422


def test_full_ml_training_prediction_history_and_customer_crud(client):
    csv_bytes = generate_demo_csv_bytes(num_rows=90, seed=101)
    up = client.post(
        "/api/datasets/upload",
        files={"file": ("telco_sample.csv", csv_bytes, "text/csv")},
    )
    assert up.status_code == 201
    ds = up.json()

    prev = client.get(f"/api/datasets/{ds['id']}/preview?limit=5")
    assert prev.status_code == 200
    assert len(prev.json()["rows"]) == 5

    val = client.post(
        f"/api/datasets/{ds['id']}/validate",
        json={"mapping": ds["column_mapping"], "sync_customers": True},
    )
    assert val.status_code == 200
    assert val.json()["validation_report"]["training_eligible"] is True

    # Customer CRUD
    create_c = client.post(
        "/api/customers",
        json={
            "dataset_id": ds["id"],
            "name": "Test Enterprise Account",
            "segment": "Enterprise Suite",
            "contract_type": "Month-to-month",
            "tenure_months": 3,
            "monthly_charges": 99.5,
            "total_charges": 298.5,
            "payment_method": "Electronic check",
            "support_tickets": 4,
            "churn_label": 0,
        },
    )
    assert create_c.status_code == 201
    cust_id = create_c.json()["id"]

    upd_c = client.put(f"/api/customers/{cust_id}", json={"support_tickets": 5})
    assert upd_c.status_code == 200
    assert upd_c.json()["support_tickets"] == 5

    # Train Logistic Regression
    lr_res = client.post(
        "/api/models/train",
        json={
            "dataset_id": ds["id"],
            "algorithm": "logistic_regression",
            "class_imbalance_strategy": "balanced",
        },
    )
    assert lr_res.status_code == 201
    lr_model = lr_res.json()
    assert lr_model["metrics"]["accuracy"] >= 0.0
    assert len(lr_model["metrics"]["confusion_matrix"]) == 2

    # Train Random Forest
    rf_res = client.post(
        "/api/models/train",
        json={"dataset_id": ds["id"], "algorithm": "random_forest"},
    )
    assert rf_res.status_code == 201
    rf_model = rf_res.json()
    assert rf_model["version"] == "v2.0"

    # Training runs persisted
    runs = client.get(f"/api/models/training-runs?dataset_id={ds['id']}")
    assert runs.status_code == 200
    assert len(runs.json()) == 2

    # Single prediction with unseen category + missing field
    single_res = client.post(
        "/api/predictions/single",
        json={
            "model_id": lr_model["id"],
            "features": {
                "Segment": "BrandNewUnseenTier",
                "Contract": "Month-to-month",
                "tenure": 2,
                "MonthlyCharges": 105.0,
                "PaymentMethod": "Electronic check",
                "support_tickets": 4,
            },
        },
    )
    assert single_res.status_code == 200
    pred = single_res.json()["prediction"]
    assert 0.0 <= pred["churn_probability"] <= 1.0
    assert pred["risk_level"] in ("Low", "Medium", "High")

    # Invalid numeric feature value should return 422
    bad_single = client.post(
        "/api/predictions/single",
        json={"model_id": lr_model["id"], "features": {"tenure": "not_a_number"}},
    )
    assert bad_single.status_code == 422

    # Batch prediction
    batch_res = client.post(
        "/api/predictions/batch",
        json={"model_id": rf_model["id"], "dataset_id": ds["id"]},
    )
    assert batch_res.status_code == 200
    run_id = batch_res.json()["run"]["id"]
    assert batch_res.json()["run"]["total_processed"] == 91

    # History, detail, export CSV
    hist = client.get("/api/predictions/history")
    assert hist.status_code == 200
    assert len(hist.json()) >= 2

    detail = client.get(f"/api/predictions/{run_id}")
    assert detail.status_code == 200
    assert len(detail.json()["predictions"]) == 91

    export = client.get(f"/api/predictions/{run_id}/export")
    assert export.status_code == 200
    assert "churn_probability" in export.text

    # Retention insights & Settings
    ret = client.get(f"/api/retention/insights?dataset_id={ds['id']}")
    assert ret.status_code == 200
    assert len(ret.json()["insights"]) >= 1

    st = client.get("/api/settings/status")
    assert st.status_code == 200
    assert st.json()["auth_mode"] == "none"
    assert st.json()["data_provider"] == "postgresql"

    # Update preferences
    pref_res = client.put(
        "/api/settings/preferences",
        json={"display_name": "Updated Analyst", "low_risk_threshold": 0.25, "high_risk_threshold": 0.70},
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["display_name"] == "Updated Analyst"

    # Delete created customer
    del_c = client.delete(f"/api/customers/{cust_id}")
    assert del_c.status_code == 200


def test_risk_level_classification():
    assert classify_risk(0.15, 0.30, 0.65) == "Low"
    assert classify_risk(0.30, 0.30, 0.65) == "Medium"
    assert classify_risk(0.64, 0.30, 0.65) == "Medium"
    assert classify_risk(0.65, 0.30, 0.65) == "High"
