"""Lightweight preview: titles + cover + score, no detail fetch.

Use this when you only need name/cover/id for a candidate picker or autocomplete.
For full metadata, hit /api/metadata instead.
"""
from fastapi import APIRouter
from pydantic import BaseModel

from ..clients.bangumi import bangumi_search
from ..clients.anilist import anilist_search

router = APIRouter(prefix="/api/preview", tags=["preview"])


class PreviewItem(BaseModel):
    """統一的 preview 形狀 — 與 show / adult-metadata-syncer 完全相同。"""
    source: str
    id: str
    title_cn: str | None = None
    title_native: str | None = None
    title_english: str | None = None
    year: str | None = None
    url: str | None = None
    cover: str | None = None
    score: float = 0
    overview: str = ""          # 簡介節錄
    aliases: list[str] = []     # 別名（romaji 等）
    hint: str = ""              # 傳回給 /api/metadata 的來源內部提示（本平台未用）


@router.get("", response_model=list[PreviewItem], operation_id="preview_search")
async def preview(q: str, source: str = "all"):
    from fastapi import HTTPException
    from ..sources import SOURCE_NAMES, enabled_names, is_enabled

    source = source.lower()
    if source != "all" and source not in SOURCE_NAMES:
        raise HTTPException(400, f"unknown source: {source!r} (expected: all, {', '.join(SOURCE_NAMES)})")
    if source != "all" and not is_enabled(source):
        raise HTTPException(400, f"來源 {source} 已停用（設定頁可重新啟用）")
    en = enabled_names()
    hits: list[PreviewItem] = []
    if source in ("all", "bangumi") and "bangumi" in en:
        hits.extend(await bangumi_search(q))
    if source in ("all", "anilist") and "anilist" in en:
        hits.extend(await anilist_search(q))
    return hits
