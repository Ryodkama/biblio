import datetime

from pydantic import BaseModel


class RSSArticle(BaseModel):
    """取得した記事の情報を表すモデル"""

    url: str
    title: str
    category: str
    pubtime: datetime.datetime
    content: str | None = None

    class Config:
        arbitrary_types_allowed = True

class RSSUrl(BaseModel):
    category: str
    url: str

class RSSConfig(BaseModel):
    name: str
    rss_urls: list[RSSUrl]
    days_threshold: int = 7

class ProcessStatus(BaseModel):
    status: str
    new_articles: int
    error: str | None = None

class RSSFeedResult(BaseModel):
    notifier_name: str
    processed_feeds: dict[str, ProcessStatus]
    total_new_articles: int
    articles: list[RSSArticle]
