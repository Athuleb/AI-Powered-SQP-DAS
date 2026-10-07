from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_quality_manager
from app.database.connection import get_db
from app.models.enums import SupplierStatus
from app.models.user import User
from app.schemas.supplier import (
    SupplierCreate,
    SupplierDetailOut,
    SupplierOut,
    SupplierStatusUpdate,
    SupplierUpdate,
)
from app.services import supplier_service

router = APIRouter(
    prefix="/suppliers",
    tags=["Suppliers"],
    responses={401: {"description": "Not authenticated"}},
)

MANAGER_ONLY = {403: {"description": "Quality manager or admin role required"}}


@router.get(
    "",
    response_model=list[SupplierOut],
    summary="List suppliers",
    description="Internal roles see all suppliers; a supplier user sees only their own.",
)
def list_suppliers(
    search: str | None = Query(None, max_length=100, description="Name, code, company or location"),
    status: SupplierStatus | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return supplier_service.list_suppliers(db, user, search=search, status=status)


@router.post(
    "",
    response_model=SupplierOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a supplier (manager/admin)",
    description="`supplierCode` is generated (SUP-NNN) when omitted.",
    responses={**MANAGER_ONLY, 409: {"description": "Supplier code already in use"}},
)
def create_supplier(
    payload: SupplierCreate, _: User = Depends(require_quality_manager), db: Session = Depends(get_db)
):
    return supplier_service.create_supplier(db, payload)


@router.get(
    "/{supplier_id}",
    response_model=SupplierDetailOut,
    summary="Supplier details with issue counts and recent issues",
    responses={404: {"description": "Supplier not found (or not visible to this user)"}},
)
def get_supplier(
    supplier_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return supplier_service.get_supplier_detail(db, user, supplier_id)


@router.put(
    "/{supplier_id}",
    response_model=SupplierOut,
    summary="Update a supplier (manager/admin)",
    description="Partial update: only the fields sent are changed. Use PATCH /status for status.",
    responses={
        **MANAGER_ONLY,
        404: {"description": "Supplier not found"},
        409: {"description": "Supplier code already in use"},
    },
)
def update_supplier(
    supplier_id: int,
    payload: SupplierUpdate,
    _: User = Depends(require_quality_manager),
    db: Session = Depends(get_db),
):
    return supplier_service.update_supplier(db, supplier_id, payload)


@router.patch(
    "/{supplier_id}/status",
    response_model=SupplierOut,
    summary="Change supplier status (manager/admin)",
    description="Suppliers are deactivated by status (INACTIVE / SUSPENDED), never deleted.",
    responses={**MANAGER_ONLY, 404: {"description": "Supplier not found"}},
)
def update_supplier_status(
    supplier_id: int,
    payload: SupplierStatusUpdate,
    _: User = Depends(require_quality_manager),
    db: Session = Depends(get_db),
):
    return supplier_service.set_supplier_status(db, supplier_id, payload.status)
