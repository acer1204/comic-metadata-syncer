"""AniList GraphQL client.

`anilist_full` returns the SAME canonical schema as `bangumi_full`. AniList
doesn't expose some Bangumi-specific fields (publisher/magazine/isbn/title_cn)
so those come back empty. AniList-only extras (genres, popularity, banner,
country, source, full_staff) are tucked into `infobox`.
"""
import re

import httpx
from rapidfuzz import fuzz

from ..config import settings
from .bangumi import empty_detail

SEARCH_QUERY = """
query ($s: String) {
  Page(perPage: 5) {
    media(search: $s, type: MANGA) {
      id
      title { romaji english native }
      format chapters volumes status startDate { year }
      description(asHtml: false)
      tags { name }
      coverImage { extraLarge large }
      siteUrl
    }
  }
}
"""

GET_QUERY = """
query ($id: Int) {
  Media(id: $id, type: MANGA) {
    id
    title { romaji english native }
    description(asHtml: false)
    format chapters volumes status
    startDate { year month day }
    endDate { year month day }
    genres
    tags { name rank }
    coverImage { extraLarge large }
    bannerImage
    averageScore meanScore popularity favourites
    staff(perPage: 20) { edges { role node { name { full } } } }
    siteUrl
    isAdult
    source
    countryOfOrigin
  }
}
"""


async def _gql(query: str, variables: dict) -> dict:
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(settings.anilist_url,
                          json={"query": query, "variables": variables})
        r.raise_for_status()
        return r.json().get("data", {})


async def anilist_search(keyword: str) -> list:
    from ..api.preview import PreviewItem as SearchHit
    data = await _gql(SEARCH_QUERY, {"s": keyword})
    media = (data or {}).get("Page", {}).get("media", []) or []
    hits = []
    for m in media:
        t = m.get("title", {})
        na = t.get("native") or ""
        ro = t.get("romaji") or ""
        en = t.get("english") or ""
        score = max(fuzz.WRatio(keyword, na),
                    fuzz.WRatio(keyword, ro),
                    fuzz.WRatio(keyword, en))
        ani_tags = m.get("tags") or []
        hits.append(SearchHit(
            source="anilist",
            id=str(m["id"]),
            title_native=na or None,
            title_romaji=ro or None,
            title_english=en or None,
            date=str(m.get("startDate", {}).get("year") or ""),
            url=m.get("siteUrl"),
            cover=(m.get("coverImage") or {}).get("extraLarge"),
            score=round(score, 1),
            has_summary=bool(m.get("description")),
            tag_count=len(ani_tags),
        ))
    return sorted(hits, key=lambda h: h.score, reverse=True)


async def anilist_get(media_id) -> dict:
    return (await _gql(GET_QUERY, {"id": int(media_id)})).get("Media") or {}


def _date_str(d: dict | None) -> str:
    if not d or not d.get("year"):
        return ""
    y = d["year"]
    mo, da = d.get("month"), d.get("day")
    if mo and da:
        return f"{y:04d}-{mo:02d}-{da:02d}"
    if mo:
        return f"{y:04d}-{mo:02d}"
    return str(y)


def _strip_html(s: str) -> str:
    if not s:
        return ""
    return re.sub(r"<br\s*/?>", "\n", s).replace("<i>", "").replace("</i>", "")


async def anilist_full(media_id) -> dict:
    """Return AniList data in the canonical (Bangumi-shaped) schema."""
    m = await anilist_get(media_id)
    d = empty_detail("anilist")
    if not m:
        return d

    t = m.get("title") or {}
    cover_obj = m.get("coverImage") or {}
    staff_edges = (m.get("staff") or {}).get("edges") or []

    authors, artists, full_staff = [], [], []
    for e in staff_edges:
        role = (e.get("role") or "")
        name = ((e.get("node") or {}).get("name") or {}).get("full")
        if not name:
            continue
        full_staff.append({"role": role, "name": name})
        r = role.lower()
        if "story" in r or "original" in r or "writer" in r:
            authors.append(name)
        elif "art" in r or "illust" in r:
            artists.append(name)

    alt = [x for x in (t.get("romaji"), t.get("english")) if x]

    sd = _date_str(m.get("startDate"))
    ed = _date_str(m.get("endDate"))
    raw_status = m.get("status") or ""
    if sd and ed:
        status_text = f"{sd} ~ {ed} ({raw_status})" if raw_status else f"{sd} ~ {ed}"
    elif sd:
        status_text = f"{sd} ~ 連載中" if raw_status == "RELEASING" else f"{sd} ~"
    else:
        status_text = raw_status

    avg = m.get("averageScore")
    rating = {
        "score": round(avg / 10, 1) if avg else None,
        "rank": None,                          # AniList has no rank
        "total": m.get("favourites"),
    }

    genres = m.get("genres") or []
    ani_tags = [tag["name"] for tag in (m.get("tags") or [])][:20]

    d.update({
        "id": str(m.get("id") or ""),
        "url": m.get("siteUrl") or "",
        "title_cn": "",                          # AniList has no Chinese title
        "title_native": t.get("native") or "",
        "summary": _strip_html(m.get("description") or ""),
        # AniList's `startDate` is when serialization began. No tankobon date.
        "serialization_start_date": sd,
        "first_volume_date": "",
        "cover": cover_obj.get("extraLarge") or cover_obj.get("large") or "",
        "platform": m.get("format") or "",
        "authors": authors,
        "artists": artists,
        "publisher": "",                         # AniList has no publisher
        "magazine": "",                          # AniList has no magazine
        "isbn": "",                              # AniList has no ISBN
        "alt_titles": alt,
        "volumes": str(m.get("volumes") or ""),
        "chapters": str(m.get("chapters") or ""),
        "status": status_text,
        "tags": genres + ani_tags,               # genres are first-class on AniList; merge into canonical tags
        "rating": rating,
        "infobox": {                             # AniList-only extras live here
            "genres": genres,
            "popularity": m.get("popularity"),
            "banner": m.get("bannerImage"),
            "is_adult": m.get("isAdult"),
            "country": m.get("countryOfOrigin"),
            "source_material": m.get("source"),
            "average_score": avg,
            "favourites": m.get("favourites"),
            "full_staff": full_staff,
        },
    })
    return d
