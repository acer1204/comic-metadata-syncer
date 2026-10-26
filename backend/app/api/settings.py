"""Read / write runtime settings via the UI.

GET returns the effective values (token is never echoed back — only a flag).
PUT accepts a partial body; only fields present are touched. To clear the
token, send an empty string (`""`).
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import runtime_settings
from ..sources import SOURCE_NAMES

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsOut(BaseModel):
    bangumi_url: str
    bangumi_token_set: bool      # token never returned; just a presence flag
    anilist_url: str
    fuzz_threshold: int
    enabled_sources: list[str]


class SettingsIn(BaseModel):
    bangumi_url: str | None = None
    bangumi_token: str | None = None   # None = leave unchanged; "" = clear
    anilist_url: str | None = None
    fuzz_threshold: int | None = Field(default=None, ge=0, le=100)
    enabled_sources: list[str] | None = None


@router.get("", response_model=SettingsOut, operation_id="get_settings")
def get_settings():
    return SettingsOut(**runtime_settings.current())


@router.put("", response_model=SettingsOut, operation_id="update_settings")
def update_settings(body: SettingsIn):
    updates = body.model_dump(exclude_none=True)
    if "enabled_sources" in updates:
        bad = [s for s in updates["enabled_sources"] if s not in SOURCE_NAMES]
        if bad:
            raise HTTPException(400, f"未知來源: {bad}（可用: {list(SOURCE_NAMES)}）")
        updates["enabled_sources"] = ",".join(updates["enabled_sources"])
    runtime_settings.update(updates)
    return SettingsOut(**runtime_settings.current())
