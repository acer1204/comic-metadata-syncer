"""Source registry helpers — 與 tvdb-metadata-syncer 的 sources/ 概念一致。

comic 版來源是 clients/bangumi.py 與 clients/anilist.py；這裡只管
「有哪些來源、哪些被啟用」。
"""
SOURCE_NAMES = ("bangumi", "anilist")


def enabled_names() -> list[str]:
    """設定裡啟用且存在的來源；停用的來源不參與搜尋。"""
    from .config import settings
    out = [s.strip().lower() for s in settings.enabled_sources.split(",") if s.strip()]
    return [s for s in out if s in SOURCE_NAMES]


def is_enabled(name: str) -> bool:
    return (name or "").lower() in enabled_names()
