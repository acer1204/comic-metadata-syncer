"""Bangumi v0 API client. Works with self-hosted bangumi/server or bgm.tv.

The canonical detail schema (returned by `bangumi_full`) is the project-wide
schema that every source must conform to. Empty values:
  - str  -> ""
  - num  -> None
  - list -> []
  - rating dict -> {"score": None, "rank": None, "total": None}
"""
import asyncio
import re

import httpx
from rapidfuzz import fuzz
from zhconv import convert

from ..config import settings

UA = "metadata-syncer/0.1 (https://github.com/local)"

CANONICAL_FIELDS = (
    "source", "id", "url",
    "match_score",                # fuzzy 相似度,給客戶端排序/挑選用
    "title_cn", "title_native",
    "summary",
    "serialization_start_date",   # 連載開始日 (第 1 話刊載日)
    "first_volume_date",          # 單行本第 1 集發售日
    "cover", "platform",
    "authors", "artists", "publisher", "magazine", "isbn",
    "alt_titles", "volumes", "chapters", "status",
    "tags", "rating", "infobox",
)


def empty_detail(source: str) -> dict:
    """Return an all-empty canonical detail for a given source."""
    return {
        "source": source,
        "id": "",
        "url": "",
        "match_score": 0,
        "title_cn": "",
        "title_native": "",
        "summary": "",
        "serialization_start_date": "",
        "first_volume_date": "",
        "cover": "",
        "platform": "",
        "authors": [],
        "artists": [],
        "publisher": "",
        "magazine": "",
        "isbn": "",
        "alt_titles": [],
        "volumes": "",
        "chapters": "",
        "status": "",
        "tags": [],
        "rating": {"score": None, "rank": None, "total": None},
        "infobox": {},
    }


def _as_list(v) -> list[str]:
    """Coerce string-or-list-or-None into list[str]."""
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v if x]
    s = str(v).strip()
    return [s] if s else []


def _headers() -> dict:
    h = {"User-Agent": UA, "Accept": "application/json"}
    if settings.bangumi_token:
        h["Authorization"] = f"Bearer {settings.bangumi_token}"
    return h


def _case_variants(s: str) -> list[str]:
    """Generate ASCII-case variants of a string (upper/lower/title)."""
    out = [s]
    has_lower = any("a" <= ch <= "z" for ch in s)
    has_upper = any("A" <= ch <= "Z" for ch in s)
    if has_lower:
        upper = re.sub(r"[A-Za-z]+", lambda m: m.group().upper(), s)
        if upper != s:
            out.append(upper)
    if has_upper:
        lower = re.sub(r"[A-Za-z]+", lambda m: m.group().lower(), s)
        if lower != s:
            out.append(lower)
    return out


async def bangumi_search(keyword: str, limit: int = 5) -> list:
    """Search books (type=1).

    Bangumi search is case-sensitive on ASCII tokens AND distinguishes
    traditional vs simplified Chinese. We fan out across case + script
    variants in parallel, dedupe by subject id, then re-rank by
    case-insensitive fuzzy score against the original keyword.
    """
    from ..api.preview import PreviewItem as SearchHit

    async def _query(kw: str):
        url = f"{settings.bangumi_url}/v0/search/subjects?limit={limit}"
        body = {"keyword": kw, "filter": {"type": [1]}}
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.post(url, json=body, headers=_headers())
            r.raise_for_status()
            return r.json().get("data", [])

    # Build the unique set of query variants
    simp = convert(keyword, "zh-cn")
    variants: list[str] = []
    for base in (keyword, simp):
        for v in _case_variants(base):
            if v not in variants:
                variants.append(v)

    # Fan out in parallel; tolerate per-variant failures
    results = await asyncio.gather(
        *(_query(v) for v in variants), return_exceptions=True
    )

    # Dedupe by subject id, keeping first-seen item
    by_id: dict[int, dict] = {}
    for items in results:
        if isinstance(items, Exception):
            continue
        for it in items:
            sid = it.get("id")
            if sid is not None and sid not in by_id:
                by_id[sid] = it

    # Re-rank by case-insensitive fuzzy score against original keyword
    kw_lo = keyword.lower()
    simp_lo = simp.lower()
    hits = []
    for item in by_id.values():
        cn = item.get("name_cn") or ""
        jp = item.get("name") or ""
        score = max(
            fuzz.WRatio(kw_lo, cn.lower()),
            fuzz.WRatio(kw_lo, jp.lower()),
            fuzz.WRatio(simp_lo, cn.lower()),
        )
        tags = item.get("tags") or []
        hits.append(SearchHit(
            source="bangumi",
            id=str(item["id"]),
            title_cn=cn or None,
            title_native=jp or None,
            date=item.get("date"),
            url=f"https://bgm.tv/subject/{item['id']}",
            cover=(item.get("images") or {}).get("large"),
            score=round(score, 1),
            has_summary=bool(item.get("summary")),
            tag_count=len(tags),
        ))
    hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:limit]


async def bangumi_get(subject_id: str) -> dict:
    """Full subject detail."""
    url = f"{settings.bangumi_url}/v0/subjects/{subject_id}"
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(url, headers=_headers())
        r.raise_for_status()
        return r.json()


def _parse_infobox(infobox: list) -> dict:
    """Bangumi infobox is a list of {key, value}; value can be str or list."""
    out: dict = {}
    for item in infobox or []:
        k = item.get("key")
        v = item.get("value")
        if isinstance(v, list):
            v = [(x.get("v") if isinstance(x, dict) else x) for x in v]
        out[k] = v
    return out


def _pick(ib: dict, *keys):
    for k in keys:
        v = ib.get(k)
        if v:
            return v
    return None


async def bangumi_full(subject_id: str) -> dict:
    """Canonical detail from Bangumi.
    Bangumi infobox keys are mostly simplified Chinese; try both."""
    raw = await bangumi_get(subject_id)
    infobox = _parse_infobox(raw.get("infobox") or [])
    images = raw.get("images") or {}
    rating = raw.get("rating") or {}

    start = _pick(infobox, "开始", "開始", "连载开始", "連載開始")
    end = _pick(infobox, "结束", "結束", "连载结束", "連載結束")
    if start and end:
        status_text = f"{start} ~ {end} (完結)"
    elif start:
        status_text = f"{start} ~ 連載中"
    else:
        status_text = ""

    d = empty_detail("bangumi")
    d.update({
        "id": str(raw.get("id") or ""),
        "url": f"https://bgm.tv/subject/{raw.get('id')}" if raw.get("id") else "",
        "title_cn": raw.get("name_cn") or "",
        "title_native": raw.get("name") or "",
        "summary": raw.get("summary") or "",
        # Bangumi's top-level `date` is the first tankobon release.
        # Serialization start is only stored as issue number (e.g. "2006年21·22号"), not a calendar date.
        "first_volume_date": raw.get("date") or "",
        "serialization_start_date": "",
        "cover": images.get("large") or images.get("common") or "",
        "platform": raw.get("platform") or "",
        "authors": _as_list(_pick(infobox, "原作", "作者", "作者/作画", "脚本")),
        "artists": _as_list(_pick(infobox, "作画", "作畫", "插画", "插畫")),
        "publisher": _pick(infobox, "出版社", "出版") or "",
        "magazine": _pick(infobox, "连载杂志", "連載雜誌", "刊载杂志") or "",
        "isbn": _pick(infobox, "ISBN") or "",
        "alt_titles": _as_list(_pick(infobox, "别名", "別名")),
        "volumes": str(_pick(infobox, "册数", "冊數", "卷数", "卷數") or ""),
        "chapters": str(_pick(infobox, "话数", "話數", "章数") or ""),
        "status": status_text,
        "tags": [t.get("name") for t in (raw.get("tags") or []) if t.get("count", 0) >= 3][:20],
        "rating": {
            "score": rating.get("score"),
            "rank": rating.get("rank"),
            "total": rating.get("total"),
        },
        "infobox": infobox,
    })
    return d
