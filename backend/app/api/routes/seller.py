from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_client_ip,
    get_optional_access_claims,
    get_user_agent,
    require_permissions,
)
from app.core.exceptions import APIException
from app.core.permissions import Permission
from app.db.session import get_db
from app.models.user import User
from app.schemas.seller import (
    SellerActivateRequest,
    SellerActivateResponse,
    SellerConvertListingRequest,
    SellerCreateListingRequest,
    SellerCsvConfirmOut,
    SellerCsvPreviewOut,
    SellerDashboardSummaryOut,
    SellerInventoryUnitOut,
    SellerListingOut,
    SellerOrderLineOut,
    SellerProfileOut,
    SellerProfileUpdateRequest,
    SellerUpdateListingRequest,
)
from app.services import seller_service

router = APIRouter()

_MAX_CSV_UPLOAD_BYTES = 1_048_576


async def _extract_csv_upload_payload(request: Request) -> tuple[str, bool, Optional[bool]]:
    content_type = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in content_type:
        form = await request.form()
        uploaded = form.get("file")
        raw_text = form.get("csv_content")
        csv_text = ""
        if hasattr(uploaded, "read"):
            raw_bytes = await uploaded.read()
            if len(raw_bytes) > _MAX_CSV_UPLOAD_BYTES:
                raise APIException(
                    message="CSV file exceeds maximum size of 1 MB.",
                    status_code=413,
                    error_code="CSV_FILE_TOO_LARGE",
                )
            try:
                csv_text = raw_bytes.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise APIException(
                    message="CSV file must be UTF-8 encoded text.",
                    status_code=422,
                    error_code="INVALID_CSV_ENCODING",
                ) from exc
        elif isinstance(raw_text, str):
            if len(raw_text.encode("utf-8")) > _MAX_CSV_UPLOAD_BYTES:
                raise APIException(
                    message="CSV content exceeds maximum size of 1 MB.",
                    status_code=413,
                    error_code="CSV_FILE_TOO_LARGE",
                )
            csv_text = raw_text
        conv_val = str(form.get("convert_and_publish") or "").strip().lower() in {
            "true",
            "1",
            "yes",
        }
        decl_raw = form.get("is_transferable_declared")
        decl_val: Optional[bool] = None
        if decl_raw is not None:
            decl_val = str(decl_raw).strip().lower() in {"true", "1", "yes"}
        return csv_text, conv_val, decl_val

    try:
        body = await request.json()
    except Exception as exc:
        raise APIException(
            message="Provide a multipart CSV file upload or JSON payload with 'csv_content'.",
            status_code=422,
            error_code="INVALID_CSV_REQUEST",
        ) from exc
    if not isinstance(body, dict):
        raise APIException(
            message="Invalid CSV upload payload.",
            status_code=422,
            error_code="INVALID_CSV_REQUEST",
        )
    csv_text = str(body.get("csv_content") or "")
    if len(csv_text.encode("utf-8")) > _MAX_CSV_UPLOAD_BYTES:
        raise APIException(
            message="CSV content exceeds maximum size of 1 MB.",
            status_code=413,
            error_code="CSV_FILE_TOO_LARGE",
        )
    conv_val = bool(body.get("convert_and_publish", False))
    decl_raw = body.get("is_transferable_declared")
    decl_val = bool(decl_raw) if decl_raw is not None else None
    return csv_text, conv_val, decl_val


@router.get("/status", response_model=Optional[SellerProfileOut], status_code=status.HTTP_200_OK)
def read_seller_status(
    current_user: User = Depends(require_permissions(Permission.BUYER_ACCESS)),
    db: Session = Depends(get_db),
):
    return seller_service.get_seller_status(db, current_user)


@router.post("/activate", response_model=SellerActivateResponse, status_code=status.HTTP_200_OK)
def activate_seller_profile(
    payload: SellerActivateRequest,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.BUYER_ACCESS)),
    claims: Optional[dict] = Depends(get_optional_access_claims),
    db: Session = Depends(get_db),
):
    session_id = str((claims or {}).get("sid") or "")
    return seller_service.activate_seller(
        db,
        user=current_user,
        payload=payload,
        access_session_id=session_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


@router.patch("/profile", response_model=SellerProfileOut, status_code=status.HTTP_200_OK)
def update_seller_profile(
    payload: SellerProfileUpdateRequest,
    current_user: User = Depends(require_permissions(Permission.SELLER_ACCESS)),
    db: Session = Depends(get_db),
):
    return seller_service.update_seller_profile(db, user=current_user, payload=payload)


@router.get("/dashboard", response_model=SellerDashboardSummaryOut, status_code=status.HTTP_200_OK)
def read_seller_dashboard(
    current_user: User = Depends(require_permissions(Permission.SELLER_ACCESS)),
    db: Session = Depends(get_db),
):
    return seller_service.get_seller_dashboard_summary(db, current_user)


@router.get("/listings", response_model=list[SellerListingOut], status_code=status.HTTP_200_OK)
def read_seller_listings(
    include_showcase: bool = Query(default=False),
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
    db: Session = Depends(get_db),
):
    return seller_service.list_seller_listings(db, current_user, include_showcase=include_showcase)


@router.post("/listings", response_model=SellerListingOut, status_code=status.HTTP_201_CREATED)
def create_seller_listing(
    payload: SellerCreateListingRequest,
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
    db: Session = Depends(get_db),
):
    return seller_service.create_seller_listing(db, user=current_user, payload=payload)


@router.patch(
    "/listings/{listing_id}",
    response_model=SellerListingOut,
    status_code=status.HTTP_200_OK,
)
def update_seller_listing(
    listing_id: int,
    payload: SellerUpdateListingRequest,
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
    db: Session = Depends(get_db),
):
    return seller_service.update_seller_listing(
        db, user=current_user, listing_id=listing_id, payload=payload
    )


@router.get(
    "/listings/{listing_id}/inventory",
    response_model=list[SellerInventoryUnitOut],
    status_code=status.HTTP_200_OK,
)
def read_seller_listing_inventory(
    listing_id: int,
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
    db: Session = Depends(get_db),
):
    return seller_service.get_listing_inventory_for_seller(
        db, user=current_user, listing_id=listing_id
    )


@router.get("/orders", response_model=list[SellerOrderLineOut], status_code=status.HTTP_200_OK)
def read_seller_orders(
    current_user: User = Depends(require_permissions(Permission.SELLER_ACCESS)),
    db: Session = Depends(get_db),
):
    return seller_service.list_seller_orders(db, current_user)


@router.get("/inventory/csv-template", status_code=status.HTTP_200_OK)
def download_inventory_csv_template(
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
):
    _ = current_user
    return Response(
        content=seller_service.generate_inventory_csv_template(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="couponmart-inventory-template.csv"'},
    )


@router.post(
    "/listings/{listing_id}/inventory/csv-preview",
    response_model=SellerCsvPreviewOut,
    status_code=status.HTTP_200_OK,
)
async def preview_seller_inventory_csv(
    listing_id: int,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
    db: Session = Depends(get_db),
):
    csv_text, _, _ = await _extract_csv_upload_payload(request)
    return seller_service.preview_inventory_csv(
        db,
        user=current_user,
        listing_id=listing_id,
        csv_content=csv_text,
    )


@router.post(
    "/listings/{listing_id}/inventory/csv-confirm",
    response_model=SellerCsvConfirmOut,
    status_code=status.HTTP_201_CREATED,
)
async def confirm_seller_inventory_csv(
    listing_id: int,
    request: Request,
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
    db: Session = Depends(get_db),
):
    csv_text, convert_and_publish, declare_transferable = await _extract_csv_upload_payload(request)
    return seller_service.confirm_inventory_csv(
        db,
        user=current_user,
        listing_id=listing_id,
        csv_content=csv_text,
        convert_and_publish=convert_and_publish,
        declare_transferable=declare_transferable,
    )


@router.post(
    "/listings/{listing_id}/convert-to-purchasable",
    response_model=SellerListingOut,
    status_code=status.HTTP_200_OK,
)
def convert_seller_showcase_listing(
    listing_id: int,
    payload: SellerConvertListingRequest,
    current_user: User = Depends(require_permissions(Permission.SELLER_MANAGE_LISTINGS)),
    db: Session = Depends(get_db),
):
    return seller_service.convert_showcase_to_purchasable(
        db,
        user=current_user,
        listing_id=listing_id,
        payload=payload,
    )
