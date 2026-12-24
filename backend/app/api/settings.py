from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg import AsyncConnection

from app.core.auth import PERMISSIONS, get_current_user, require_permission
from app.core.database import get_db
from app.schemas.settings import (
    BatchUpdateRequest,
    ChangeHistoryResponse,
    RollbackResponse,
    SettingsListResponse,
    UpdateSettingRequest,
    UpdateSettingResponse,
)
from app.services.settings_service import (
    get_all_settings,
    get_change_history,
    get_setting,
    rollback_change,
    update_setting,
)

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


@router.get("", response_model=SettingsListResponse)
async def list_settings(
    category: str | None = Query(None),
    search: str | None = Query(None),
    context: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    conn: AsyncConnection = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    settings, total = await get_all_settings(conn, category, search, context, page, limit)
    return {
        "data": settings,
        "pagination": {"total": total, "page": page, "limit": limit},
    }


@router.get("/history", response_model=ChangeHistoryResponse)
async def list_change_history(
    parameter_name: str | None = Query(None, alias="parameterName"),
    start_date: str | None = Query(None, alias="startDate"),
    end_date: str | None = Query(None, alias="endDate"),
    changed_by: str | None = Query(None, alias="changedBy"),
    conn: AsyncConnection = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    history = await get_change_history(conn, parameter_name, start_date, end_date, changed_by)
    return {"data": history}


@router.get("/{name}")
async def get_single_setting(
    name: str,
    conn: AsyncConnection = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    setting = await get_setting(conn, name)
    if not setting:
        raise HTTPException(status_code=404, detail=f"Setting '{name}' not found")
    return setting


# Declared before "/{name}", which would otherwise match "/batch" first.
@router.post("/batch", response_model=dict)
async def batch_update_settings(
    body: BatchUpdateRequest,
    conn: AsyncConnection = Depends(get_db),
    user: dict = Depends(require_permission("write:user")),
):
    results = []
    for change in body.changes:
        result = await update_setting(
            conn,
            change.name,
            change.value,
            user["username"],
            body.notes,
            body.apply_immediately,
            permissions=PERMISSIONS[user["role"]],
        )
        if not result["success"]:
            status = "failed"
        else:
            status = "applied" if result["applied"] else "pending"
        results.append({"name": change.name, "status": status, **result})
    return {"success": all(r["success"] for r in results), "changes": results}


@router.post("/{name}", response_model=UpdateSettingResponse)
async def update_single_setting(
    name: str,
    body: UpdateSettingRequest,
    conn: AsyncConnection = Depends(get_db),
    user: dict = Depends(require_permission("write:user")),
):
    result = await update_setting(
        conn,
        name,
        body.value,
        user["username"],
        body.notes,
        body.apply_immediately,
        permissions=PERMISSIONS[user["role"]],
    )
    if not result["success"]:
        status_code = 403 if result.get("forbidden") else 400
        raise HTTPException(status_code=status_code, detail=result["message"])
    return result


@router.post("/rollback/{change_id}", response_model=RollbackResponse)
async def rollback_setting_change(
    change_id: int,
    conn: AsyncConnection = Depends(get_db),
    user: dict = Depends(require_permission("rollback")),
):
    result = await rollback_change(
        conn, change_id, user["username"], permissions=PERMISSIONS[user["role"]]
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result
