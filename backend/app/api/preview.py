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
    hits: list[PreviewItem] = []
    if source in ("all", "bangumi"):
        hits.extend(await bangumi_search(q))
    if source in ("all", "anilist"):
        hits.extend(await anilist_search(q))
    return hits
