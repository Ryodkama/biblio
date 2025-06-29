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
def test_fetch_rss(mock_feedparser: MagicMock, rss_fetcher: RSSFetcher) -> None:
    # 最近の日時を作成
    recent_datetime = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(days=2)
    recent_date_str = recent_datetime.strftime("%a, %d %b %Y %H:%M:%S +0000")

    # エントリーを辞書として作成
    mock_entry = MagicMock()

    # 辞書としてのアクセスを可能にする設定
    entry_data = {
        "link": "http://example.com/article1",
        "title": "Test Article 1",
        "published": recent_date_str,
        "summary": "This is a test article.",
        "content": "Test article content",  # contentフィールドを追加
    }

    # 属性としてのアクセスも可能に
    mock_entry.published = recent_date_str

    # 辞書アクセスを設定
    mock_entry.__getitem__.side_effect = lambda key: entry_data[key]

    # entry.get() の呼び出しをサポート
    def mock_get(key: str, default: str | None = None) -> str | None:
        return entry_data.get(key, default)

    mock_entry.get = mock_get

    # モックの設定
    mock_response = MagicMock()
    mock_response.entries = [mock_entry]
    mock_response.feed = MagicMock(updated=recent_date_str)
    mock_feedparser.return_value = mock_response

    articles = rss_fetcher.fetch_rss("http://example.com/rss", "Tech")

    # アサーション
    assert len(articles) == 1, f"Expected exactly one article, got {len(articles)}"
    assert articles[0].url == "http://example.com/article1", f"Expected url to be 'http://example.com/article1', got {articles[0].url}"
    assert articles[0].title == "Test Article 1", f"Expected title to be 'Test Article 1', got {articles[0].title}"
    assert articles[0].category == "Tech", f"Expected category to be 'Tech', got {articles[0].category}"


def test_str2datetime(rss_fetcher: RSSFetcher) -> None:
    expected_year = 2022
    expected_month = 9
    expected_day = 20
    time_str = "Tue, 20 Sep 2022 16:05:47 +0000"
    dt = rss_fetcher.str2datetime(time_str)
    assert dt.year == expected_year, f"Expected year {expected_year}, got {dt.year}"
    assert dt.month == expected_month, f"Expected month 9, got {dt.month}"
    assert dt.day == expected_day, f"Expected day 20, got {dt.day}"


def test_is_recently_published(rss_fetcher: RSSFetcher) -> None:
    recent_date = (datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(days=3)).strftime("%a, %d %b %Y %H:%M:%S +0000")
    old_date = (datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(days=10)).strftime("%a, %d %b %Y %H:%M:%S +0000")

    assert rss_fetcher.is_recently_published(recent_date) is True, "Expected recently published article."
    assert rss_fetcher.is_recently_published(old_date) is False, "Expected not recently published article."


@patch("src.services.article_collector.application.v1.services.rss_fetcher.RSSFetcher.fetch_rss")
def test_fetch_rss_feeds(mock_fetch_rss: MagicMock, rss_fetcher: RSSFetcher, rss_config: RSSConfig) -> None:
    # モックの設定
    mock_fetch_rss.return_value = [
        RSSArticle(
            url="http://example.com/article1",
            title="Test Article 1",
            category="Tech",
            pubtime=datetime.datetime.now(tz=datetime.UTC),
            content="This is a test article.",
        ),
    ]

    result = rss_fetcher.fetch_rss_feeds(rss_config)

    assert result.notifier_name == "Test RSS", f"Expected notifier_name to be 'Test RSS', got {result.notifier_name}"
    assert len(result.articles) == 1, f"Expected exactly one article in result.articles, got {len(result.articles)}"
    assert result.total_new_articles == 1, f"Expected total_new_articles to be 1, got {result.total_new_articles}"
