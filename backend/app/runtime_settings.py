"""Runtime settings overlay.

Layer cake (lowest → highest precedence):
  1. defaults baked into pydantic Settings
  2. env vars / .env file (loaded by pydantic at startup)
  3. JSON file at /app/data/settings.json (written by the /api/settings PUT)

`load_from_disk()` applies layer 3 on top of `settings`. `update()` writes the
file and mutates `settings` in-place so clients (bangumi.py, anilist.py) see
the new values on their next call.
"""
import json
from pathlib import Path

from .config import settings

# Anything outside this set is rejected by update().
WRITABLE_KEYS = {"bangumi_url", "bangumi_token", "anilist_url", "fuzz_threshold",
                 "enabled_sources"}

# File path lives under the data volume (./data on host).
SETTINGS_FILE = Path("/app/data/settings.json")


def load_from_disk() -> None:
    """Apply any saved overrides to the live settings singleton."""
    if not SETTINGS_FILE.exists():
        return
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return
    for k, v in (data or {}).items():
        if k in WRITABLE_KEYS:
            setattr(settings, k, v)


def update(updates: dict) -> None:
    """Persist a partial update and live-apply it."""
    clean = {k: v for k, v in (updates or {}).items() if k in WRITABLE_KEYS}
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    existing: dict = {}
    if SETTINGS_FILE.exists():
        try:
            existing = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    existing.update(clean)
    SETTINGS_FILE.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    for k, v in clean.items():
        setattr(settings, k, v)


def current() -> dict:
    """Effective values for the UI. Token never returned — only a presence flag."""
    from .sources import enabled_names
    return {
        "bangumi_url": settings.bangumi_url,
        "bangumi_token_set": bool(settings.bangumi_token),
        "anilist_url": settings.anilist_url,
        "fuzz_threshold": settings.fuzz_threshold,
        "enabled_sources": enabled_names(),
    }
