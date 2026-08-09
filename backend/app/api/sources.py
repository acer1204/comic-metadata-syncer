"""列出平台目前的 metadata 來源與其狀態（與 tvdb-metadata-syncer 同 schema）。"""
from fastapi import APIRouter
from pydantic import BaseModel

from ..config import settings
from ..sources import SOURCE_NAMES, is_enabled

router = APIRouter(prefix="/api/sources", tags=["sources"])


class SourceStatus(BaseModel):
    name: str
    enabled: bool        # 設定頁的啟用開關（停用的來源不參與搜尋）
    ready: bool          # 現在就能查
    requires_key: bool   # 是否必須要 API key（bangumi token 是選配，不算必須）
    nfo_crawl: bool      # comic 版沒有 NFO 爬蟲，一律 false（與 TVDB 版 schema 對齊）


@router.get("", response_model=list[SourceStatus], operation_id="list_sources")
def list_sources():
    """回傳所有來源。bangumi/anilist 都不需要 key，ready 恆為 true。"""
    return [
        SourceStatus(name=n, enabled=is_enabled(n), ready=True,
                     requires_key=False, nfo_crawl=False)
        for n in SOURCE_NAMES
    ]
