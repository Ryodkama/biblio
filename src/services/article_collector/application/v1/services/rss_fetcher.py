import datetime
import logging

import dateutil.parser
import feedparser

from src.services.article_collector.domain.entities.rss import ProcessStatus, RSSArticle, RSSConfig, RSSFeedResult

logger = logging.getLogger(__name__)




# RSS取得クラス
class RSSFetcher:
    def __init__(self, days_threshold: int = 7) -> None:
        self.days_threshold = days_threshold

    def fetch_rss(self, rss_url: str, category: str) -> list[RSSArticle]:
        """
        指定されたURLからRSSフィードを取得し、記事情報をリストで返す

        Args:
            rss_url (str): RSS URL
            category (str): カテゴリ

        Returns:
            List[RSSArticle]: 取得された記事情報のリスト

        """
        try:
            logger.info("Fetching RSS feed from %s", rss_url)
            rss_result = feedparser.parse(rss_url)

            if not rss_result.entries:
                logger.warning("No entries found in RSS feed from %s", rss_url)
                return []

             # フィード全体が最近更新されているか確認
            if hasattr(rss_result.feed, "updated"):
                logger.info("RSS更新日時: %s", rss_result.feed.updated)
                if not self.is_recently_published(rss_result.feed.updated):
                    logger.info("Skip RSS %s  - No update recently", rss_url)
                    return []
            articles = []
            for entry in rss_result.entries:
                # 公開日が最近でない場合はスキップ
                if not self.is_recently_published(entry.published):
                    logger.info("Skip RSS %s - No update recently", rss_url)
                    continue

                # 記事情報を処理
                article = self.process_entry(entry, category)
                if article:
                    articles.append(article)

        except (ValueError, AttributeError):
            logger.exception("Error fetching RSS feed")
            raise
        else:
            logger.info("Fetched %d articles from %s", len(articles), rss_url)
            return articles

    def str2datetime(self, time_str: str) -> datetime.time:
        """
        ブログテキストの日付形式をdatetimeに変換

        Args:
            time_str (str): 日付と時刻の文字列(例: "Tue, 20 Sep 2022 16:05:47 +0000")

        Returns:
            datetime: パースされたdatetimeオブジェクト

        """
        return dateutil.parser.parse(time_str, ignoretz=True).replace(tzinfo=datetime.UTC)

    def is_recently_published(self, pubdate: str) -> bool:
        """
        公開日が最近かどうかを確認

        Args:
            pubdate (str): 公開日時

        Returns:
            bool: 最近公開されていればTrue、そうでなければFalse

        """
        elapsed_time = datetime.datetime.now(tz=datetime.UTC) - self.str2datetime(pubdate)
        logger.info("経過時間: %s", elapsed_time)

        return not (elapsed_time.days > self.days_threshold)

    async def fetch_rss_feeds(self, config: RSSConfig) -> RSSFeedResult:
        """
        複数のRSSフィードを取得し、結果をまとめる

        Args:
            config (RSSConfig): RSS設定
                - name: 設定名
                - rss_urls: RSS URLリスト
                - days_threshold: 日数の閾値
        Returns:
            RSSFeedResult: 処理結果の概要と記事リスト
                - notifier_name: 設定名
                - processed_feeds: 処理されたフィードのステータス
                - total_new_articles: 新しい記事の総数
                - articles: 取得された記事のリスト

        """
        processed_feeds = {}
        total_new_articles = 0
        articles = []

        for rss_url in config.rss_urls:
            try:
                feed_articles = self.fetch_rss(rss_url.url, rss_url.category)
                new_articles_count = len(feed_articles)
                total_new_articles += new_articles_count
                articles.extend(feed_articles)

                processed_feeds[rss_url.url] = ProcessStatus(
                    status="success",
                    new_articles=new_articles_count,
                    error=None,
                )
            except Exception as e:
                logger.exception("Error processing RSS feed %s", rss_url.url)
                processed_feeds[rss_url.url] = ProcessStatus(
                    status="error",
                    new_articles=0,
                    error=str(e),
                )

        return RSSFeedResult(
            notifier_name=config.name,
            processed_feeds=processed_feeds,
            total_new_articles=total_new_articles,
            articles=articles,
        )

    def process_entry(self, entry: dict, category: str) -> RSSArticle | None:
        """
        RSSエントリを処理して記事情報を取得

        Args:
            entry (dict): RSSエントリ
            category (str): カテゴリ

        Returns:
            RSSArticle | None: 処理された記事情報、またはNone

        """
        try:
            return RSSArticle(
                url=entry["link"],
                title=entry["title"],
                category=category,
                pubtime=self.str2datetime(entry["published"]),
                content = entry.get("summary") or entry.get("description") or "",
            )
        except Exception:
            logger.exception("Error processing entry")
            return None
