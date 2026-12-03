"""Owner-scoped customer CRUD, filtering, sorting, and pagination routes."""

import math
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_repo
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.database.base import DataRepository
from app.schemas.common import UserContext
from app.schemas.customer import CustomerCreate, CustomerListResponse, CustomerRecord, CustomerUpdate

router = APIRouter(prefix="/api/customers", tags=["Customers"])


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.get("", response_model=CustomerListResponse)
def list_customers(
    dataset_id: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    churn_status: Optional[str] = Query(default=None, pattern="^(active|churned|unknown)$"),
    risk_level: Optional[str] = Query(default=None, pattern="^(Low|Medium|High)$"),
    segment: Optional[str] = Query(default=None),
    contract_type: Optional[str] = Query(default=None),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
) -> CustomerListResponse:
    active_ds_id = dataset_id
    if active_ds_id:
        if not repo.get_dataset(user.user_id, active_ds_id):
            raise NotFoundError("Dataset", active_ds_id)
    else:
        datasets = repo.list_datasets(user.user_id)
        if datasets:
            active_ds_id = datasets[0]["id"]

    if not active_ds_id:
        return CustomerListResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)

    items, total = repo.list_customers(
        owner_user_id=user.user_id,
        dataset_id=active_ds_id,
        search=search,
        churn_status=churn_status,
        risk_level=risk_level,
        segment=segment,
        contract_type=contract_type,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return CustomerListResponse(
        items=[CustomerRecord(**c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=CustomerRecord, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
) -> CustomerRecord:
    dataset_id = payload.dataset_id
    is_demo = False
    if dataset_id:
        ds = repo.get_dataset(user.user_id, dataset_id)
        if not ds:
            raise NotFoundError("Dataset", dataset_id)
        is_demo = bool(ds.get("is_demo", False))
    else:
        datasets = repo.list_datasets(user.user_id)
        if datasets:
            dataset_id = datasets[0]["id"]
            is_demo = bool(datasets[0].get("is_demo", False))

    now = _now_iso()
    cust_id = f"cust_{uuid.uuid4().hex[:12]}"
    attrs = dict(payload.attributes or {})
    if payload.tenure_months is not None and "tenure" not in attrs:
        attrs["tenure"] = payload.tenure_months
    if payload.monthly_charges is not None and "MonthlyCharges" not in attrs:
        attrs["MonthlyCharges"] = payload.monthly_charges
    if payload.total_charges is not None and "TotalCharges" not in attrs:
        attrs["TotalCharges"] = payload.total_charges
    if payload.contract_type and "Contract" not in attrs:
        attrs["Contract"] = payload.contract_type
    if payload.payment_method and "PaymentMethod" not in attrs:
        attrs["PaymentMethod"] = payload.payment_method
    if payload.segment and "Segment" not in attrs:
        attrs["Segment"] = payload.segment
    if payload.support_tickets is not None and "support_tickets" not in attrs:
        attrs["support_tickets"] = payload.support_tickets

    record = {
        "id": cust_id,
        "dataset_id": dataset_id,
        "external_customer_id": payload.external_customer_id or f"CUST-{cust_id[-6:].upper()}",
        "name": payload.name,
        "email": payload.email,
        "segment": payload.segment,
        "contract_type": payload.contract_type,
        "tenure_months": payload.tenure_months,
        "monthly_charges": payload.monthly_charges,
        "total_charges": payload.total_charges,
        "payment_method": payload.payment_method,
        "support_tickets": payload.support_tickets or 0,
        "churn_label": payload.churn_label,
        "risk_score": None,
        "risk_level": None,
        "is_demo": is_demo,
        "attributes": attrs,
        "created_at": now,
        "updated_at": now,
    }
    return CustomerRecord(**repo.create_customer(user.user_id, record))


@router.get("/{customer_id}", response_model=CustomerRecord)
def get_customer(
    customer_id: str,
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
) -> CustomerRecord:
    cust = repo.get_customer(user.user_id, customer_id)
    if not cust:
        raise NotFoundError("Customer", customer_id)
    return CustomerRecord(**cust)


@router.put("/{customer_id}", response_model=CustomerRecord)
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
) -> CustomerRecord:
    existing = repo.get_customer(user.user_id, customer_id)
    if not existing:
        raise NotFoundError("Customer", customer_id)
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    updates["updated_at"] = _now_iso()
    updated = repo.update_customer(user.user_id, customer_id, updates)
    if not updated:
        raise NotFoundError("Customer", customer_id)
    return CustomerRecord(**updated)


@router.delete("/{customer_id}")
def delete_customer(
    customer_id: str,
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
):
    deleted = repo.delete_customer(user.user_id, customer_id)
    if not deleted:
        raise NotFoundError("Customer", customer_id)
    return {"success": True, "deleted_id": customer_id}
