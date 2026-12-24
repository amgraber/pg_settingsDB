from datetime import datetime

from pydantic import BaseModel


class PostgresSetting(BaseModel):
    name: str
    current_value: str | None
    unit: str | None
    category: str | None
    short_desc: str | None
    extra_desc: str | None
    context: str | None
    vartype: str | None
    source: str | None
    min_val: str | None
    max_val: str | None
    enumvals: list[str] | None
    boot_val: str | None
    reset_val: str | None
    pending_restart: bool | None
    can_modify: bool = False


class SettingsListResponse(BaseModel):
    data: list[PostgresSetting]
    pagination: dict


class UpdateSettingRequest(BaseModel):
    value: str
    notes: str | None = None
    apply_immediately: bool = True


class SettingChange(BaseModel):
    name: str
    value: str


class BatchUpdateRequest(BaseModel):
    changes: list[SettingChange]
    notes: str | None = None
    apply_immediately: bool = False


class ChangeHistoryEntry(BaseModel):
    id: int
    parameter_name: str
    old_value: str | None
    new_value: str | None
    changed_by: str
    changed_at: datetime
    change_context: str | None
    applied: bool
    applied_at: datetime | None
    notes: str | None


class ChangeHistoryResponse(BaseModel):
    data: list[ChangeHistoryEntry]


class UpdateSettingResponse(BaseModel):
    success: bool
    change_id: int | None = None
    requires_restart: bool = False
    applied: bool = False
    message: str


class RollbackResponse(BaseModel):
    success: bool
    new_change_id: int | None = None
    message: str
