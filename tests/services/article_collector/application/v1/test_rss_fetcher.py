import datetime
from unittest.mock import MagicMock, patch

import pytest

from src.services.article_collector.application.v1.services.rss_fetcher import RSSFetcher
from src.services.article_collector.domain.entities.rss import RSSArticle, RSSConfig, RSSUrl


@pytest.fixture
def rss_fetcher() -> RSSFetcher:
    return RSSFetcher(days_threshold=7)

@pytest.fixture
def rss_config() -> RSSConfig:
    return RSSConfig(
        name="Test RSS",
        rss_urls=[RSSUrl(category="Tech", url="http://example.com/rss")],
        days_threshold=7,
    )

@patch("src.services.article_collector.application.v1.services.rss_fetcher.feedparser.parse")
def test_fetch_rss(mock_feedparser : MagicMock, rss_fetcher : RSSFetcher) -> None:
    # モックの設定
    mock_feedparser.return_value = MagicMock(
        entries=[
            {
                "link": "http://example.com/article1",
                "title": "Test Article 1",
                "published": "Tue, 20 Sep 2022 16:05:47 +0000",
                "summary": "This is a test article.",
            },
        ],
    )

    articles = rss_fetcher.fetch_rss("http://example.com/rss", "Tech")

    if len(articles) != 1:
        raise ValueError("Expected exactly one article.")
    if articles[0].url != "http://example.com/article1":
        raise ValueError("Expected url to be 'http://example.com/article1'")
    if articles[0].title != "Test Article 1":
        raise ValueError("Expected title to be 'Test Article 1'")
    if articles[0].category != "Tech":
        raise ValueError("Expected category to be 'Tech'")

def test_str2datetime(rss_fetcher: RSSFetcher) -> None:
    expected_year = 2022
    expected_month = 9
    expected_day = 20
    time_str = "Tue, 20 Sep 2022 16:05:47 +0000"
    dt = rss_fetcher.str2datetime(time_str)
    if dt.year != expected_year:
        raise ValueError("Expected year " +expected_year+ " got "+dt.year)
    if dt.month != expected_month:
        raise ValueError("Expected month 9, got " + dt.month)
    if dt.day != expected_day:
        raise ValueError("Expected day 20, got " + dt.day)

def test_is_recently_published(rss_fetcher : RSSFetcher) -> None:
    recent_date = (datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(days=3)).strftime("%a, %d %b %Y %H:%M:%S +0000")
    old_date = (datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(days=10)).strftime("%a, %d %b %Y %H:%M:%S +0000")

    if not rss_fetcher.is_recently_published(recent_date):
        raise ValueError("Expected recently published article.")
    if rss_fetcher.is_recently_published(old_date):
        raise ValueError("Expected not recently published article.")

@patch("src.services.article_collector.application.v1.services.rss_fetcher.RSSFetcher.fetch_rss")
def test_fetch_rss_feeds(mock_fetch_rss: MagicMock, rss_fetcher: RSSFetcher, rss_config: RSSConfig) -> None:
    # モックの設定
    mock_fetch_rss.return_value = [
        RSSArticle(
            url="http://example.com/article1",
            title="Test Article 1",
            category="Tech",
            pubtime=datetime.now(),
            content="This is a test article.",
        ),
    ]

    result = pytest.run(rss_fetcher.fetch_rss_feeds(rss_config))

    if result.notifier_name != "Test RSS":
        raise ValueError("Expected notifier_name to be 'Test RSS'")
    if len(result.articles) != 1:
        raise ValueError("Expected exactly one article in result.articles")
    if result.total_new_articles != 1:
        raise ValueError("Expected total_new_articles to be 1")
