"""Full metadata: returns canonical-shape details for the top-N candidates of
each source, globally ranked by fuzzy score against the query.

Response shape:
    {
      "query": "...",
      "sources": [
        { "source": "bangumi", "id": "...", "match_score": 100, ...23 canonical fields },
        ...
      ]
    }

`source` accepts "all" (default), "bangumi", or "anilist" — same semantics as
/api/preview. When narrowed, only that source contributes entries.
A source with zero hits still contributes one empty entry so the client knows
the source was tried.
"""
import asyncio

import httpx
from fastapi import APIRouter, HTTPException

from ..clients.bangumi import bangumi_search, bangumi_full, empty_detail
from ..clients.anilist import anilist_search, anilist_full

router = APIRouter(prefix="/api/metadata", tags=["metadata"])

CANDIDATES_PER_SOURCE = 3  # how many top hits to return per source

_FETCHERS = {
    "bangumi": bangumi_full,
    "anilist": anilist_full,
}


@router.get("", operation_id="metadata_search")
async def metadata(q: str, source: str = "all"):
    from ..sources import SOURCE_NAMES, enabled_names, is_enabled

    source = source.lower()
    if source != "all" and source not in SOURCE_NAMES:
        raise HTTPException(400, f"unknown source: {source!r} (expected: all, {', '.join(SOURCE_NAMES)})")
    if source != "all" and not is_enabled(source):
        raise HTTPException(400, f"來源 {source} 已停用（設定頁可重新啟用）")
    en = enabled_names()
    want_bgm = source in ("all", "bangumi") and "bangumi" in en
    want_ani = source in ("all", "anilist") and "anilist" in en

    # Always probe Bangumi for the title-translation bridge, even when caller
    # asked for AniList only — otherwise Chinese queries return zero AniList hits.
    # （bangumi 被停用時不 probe，AniList 直接用原始 query）
    bgm_probe = await bangumi_search(q, limit=CANDIDATES_PER_SOURCE) if "bangumi" in en else []
    bgm_hits = bgm_probe if want_bgm else []

    ani_q = bgm_probe[0].title_native if (bgm_probe and bgm_probe[0].title_native) else q
    ani_hits = (await anilist_search(ani_q))[:CANDIDATES_PER_SOURCE] if want_ani else []

    tasks = [bangumi_full(h.id) for h in bgm_hits] + [anilist_full(h.id) for h in ani_hits]
    details = await asyncio.gather(*tasks) if tasks else []

    bgm_details = details[: len(bgm_hits)]
    ani_details = details[len(bgm_hits):]

    for d, h in zip(bgm_details, bgm_hits):
        d["match_score"] = h.score
    for d, h in zip(ani_details, ani_hits):
        d["match_score"] = h.score

    sources = list(bgm_details) + list(ani_details)
    if want_bgm and not bgm_details:
        sources.append(empty_detail("bangumi"))
    if want_ani and not ani_details:
        sources.append(empty_detail("anilist"))

    sources.sort(key=lambda x: x["match_score"], reverse=True)

    return {"query": q, "sources": sources}


@router.get("/{source}/{item_id}", operation_id="metadata_by_id", summary="Metadata by id")
async def metadata_by_id(source: str, item_id: str):
    """Fetch one item's full canonical detail directly by (source, id).

    Useful when the client already picked a candidate from /api/preview and
    just wants its complete metadata. Returns the canonical detail object
    flat (no `sources` wrapper). `match_score` is set to 100 because the
    caller has confirmed this is the right pick.
    """
    fetcher = _FETCHERS.get(source.lower())
    if fetcher is None:
        raise HTTPException(400, f"unknown source: {source!r} (expected: bangumi, anilist)")
    from ..sources import is_enabled
    if not is_enabled(source):
        raise HTTPException(400, f"來源 {source} 已停用（設定頁可重新啟用）")
    try:
        detail = await fetcher(item_id)
    except httpx.HTTPStatusError as e:
        # 400 = invalid id format, 404 = valid format but no such subject — both map to 404 here
        if e.response.status_code in (400, 404):
            raise HTTPException(404, f"{source} id {item_id} not found")
        raise HTTPException(502, f"upstream {source} error: {e.response.status_code}")
    if not detail.get("id"):
        raise HTTPException(404, f"{source} id {item_id} not found")
    detail["match_score"] = 100
    return detail
