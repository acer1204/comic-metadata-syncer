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
    source: str
    id: str
    title_cn: str | None = None
    title_native: str | None = None
    title_romaji: str | None = None
    title_english: str | None = None
    date: str | None = None
    url: str | None = None
    cover: str | None = None
    score: float = 0
    has_summary: bool = False   # 該來源有沒有提供 summary/description
    tag_count: int = 0          # 該來源附給這部作品的 tag 數量


@router.get("", response_model=list[PreviewItem])
async def preview(q: str, source: str = "all"):
    from fastapi import HTTPException
    from ..sources import SOURCE_NAMES, enabled_names, is_enabled

    if source != "all" and source in SOURCE_NAMES and not is_enabled(source):
        raise HTTPException(400, f"來源 {source} 已停用（設定頁可重新啟用）")
    en = enabled_names()
    hits: list[PreviewItem] = []
    if source in ("all", "bangumi") and "bangumi" in en:
        hits.extend(await bangumi_search(q))
    if source in ("all", "anilist") and "anilist" in en:
        hits.extend(await anilist_search(q))
    return hits
