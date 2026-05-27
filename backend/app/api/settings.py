"""Read / write runtime settings via the UI.

GET returns the effective values (token is never echoed back — only a flag).
PUT accepts a partial body; only fields present are touched. To clear the
token, send an empty string (`""`).
"""
from fastapi import APIRouter
from pydantic import BaseModel, Field

from .. import runtime_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


class SettingsOut(BaseModel):
    bangumi_url: str
    bangumi_token_set: bool      # token never returned; just a presence flag
    anilist_url: str
    fuzz_threshold: int


class SettingsIn(BaseModel):
    bangumi_url: str | None = None
    bangumi_token: str | None = None   # None = leave unchanged; "" = clear
    anilist_url: str | None = None
    fuzz_threshold: int | None = Field(default=None, ge=0, le=100)


@router.get("", response_model=SettingsOut)
def get_settings():
    return SettingsOut(**runtime_settings.current())


@router.put("", response_model=SettingsOut)
def update_settings(body: SettingsIn):
    updates = body.model_dump(exclude_none=True)
    runtime_settings.update(updates)
    return SettingsOut(**runtime_settings.current())
