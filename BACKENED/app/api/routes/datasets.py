"""Owner-scoped dataset upload, demo load, preview, and validation routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.api.deps import get_dataset_service, get_repo
from app.core.dependencies import get_current_user
from app.database.base import DataRepository
from app.schemas.common import UserContext
from app.schemas.dataset import DatasetPreviewResponse, DatasetSummary, DatasetValidateRequest
from app.services.dataset_service import DatasetService
from app.services.demo_service import load_demo_dataset

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])


@router.post("/upload", response_model=DatasetSummary, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(default=None),
    user: UserContext = Depends(get_current_user),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetSummary:
    content = await file.read()
    ds = service.upload_csv(
        owner_user_id=user.user_id,
        filename=file.filename or "dataset.csv",
        content=content,
        dataset_name=dataset_name,
        is_demo=False,
    )
    return DatasetSummary(**ds)


@router.post("/demo", response_model=DatasetSummary, status_code=status.HTTP_201_CREATED)
def create_demo_dataset(
    user: UserContext = Depends(get_current_user),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetSummary:
    ds = load_demo_dataset(service, owner_user_id=user.user_id)
    return DatasetSummary(**ds)


@router.get("", response_model=List[DatasetSummary])
def list_datasets(
    user: UserContext = Depends(get_current_user),
    repo: DataRepository = Depends(get_repo),
) -> List[DatasetSummary]:
    return [DatasetSummary(**d) for d in repo.list_datasets(user.user_id)]


@router.get("/{dataset_id}", response_model=DatasetSummary)
def get_dataset(
    dataset_id: str,
    user: UserContext = Depends(get_current_user),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetSummary:
    return DatasetSummary(**service.get_dataset_or_404(user.user_id, dataset_id))


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
def preview_dataset(
    dataset_id: str,
    limit: int = Query(default=25, ge=1, le=100),
    user: UserContext = Depends(get_current_user),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetPreviewResponse:
    return DatasetPreviewResponse(**service.preview_dataset(user.user_id, dataset_id, limit=limit))


@router.post("/{dataset_id}/validate", response_model=DatasetSummary)
def validate_dataset(
    dataset_id: str,
    payload: DatasetValidateRequest,
    user: UserContext = Depends(get_current_user),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetSummary:
    updated = service.validate_and_sync(
        owner_user_id=user.user_id,
        dataset_id=dataset_id,
        mapping=payload.mapping,
        sync_customers=payload.sync_customers,
    )
    return DatasetSummary(**updated)


@router.delete("/{dataset_id}", status_code=status.HTTP_200_OK)
def delete_dataset(
    dataset_id: str,
    user: UserContext = Depends(get_current_user),
    service: DatasetService = Depends(get_dataset_service),
    repo: DataRepository = Depends(get_repo),
):
    ds = service.get_dataset_or_404(user.user_id, dataset_id)
    service.storage.delete_object(ds["storage_path"])
    if ds.get("processed_path"):
        service.storage.delete_object(ds["processed_path"])
    repo.delete_dataset(user.user_id, dataset_id)
    return {"success": True, "deleted_id": dataset_id}
