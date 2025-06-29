import logging

import html2text
import readability
import requests

from src.services.nlp_processer.domain.entities.article import Article
from src.services.nlp_processer.domain.entities.gemini_config import GeminiConfig, NlpProcesserGenerateConfig, NlpProcesserResponseSchema
from src.services.nlp_processer.infrastructure.cache.cache_service import CacheService
from src.services.nlp_processer.infrastructure.external_services.gemini.gemini_client import GeminiClient

logger = logging.getLogger(__name__)


class NlpProcessService:
    def __init__(self, gemini_config: GeminiConfig, cache_service: CacheService | None = None) -> None:
        self.nlp_processer_config = gemini_config
        self.cache_service = cache_service

    def process_article(self, article_content: Article) -> NlpProcesserResponseSchema:
        # キャッシュから結果を確認
        if self.cache_service:
            cached_result = self.cache_service.get_nlp_result_cache(article_content.content)
            if cached_result:
                logger.info("NLP result found in cache")
                return NlpProcesserResponseSchema(
                    summary=cached_result["summary"],
                    tags=cached_result["tags"],
                )

        # キャッシュにない場合はGemini APIを呼び出し
        logger.info("Processing article with Gemini API")
        client = GeminiClient(self.nlp_processer_config)
        generate_config = NlpProcesserGenerateConfig(
            content=(
                f"あなたは優秀なニュース記事のライターです。与えられた記事を参照し、"
                f"記事の要約(summary)と記事の分類をするためのタグ(tags)を考えてください。"
                f"これはニュースアプリの記事の要約文とタグ付けを行うためのものなのでそれを踏まえて文章を考えてください。\n"
                f"記事の要約は200文字程度で、記事の内容を簡潔にまとめてください。\n"
                f"出力の際は与えられたフォーマットに従って出力してください。\n"
                f"記事のタイトルは次のとおりです\n{article_content.title}\n"
                f"記事の本文は以下のとおりです。\n{article_content.content}"
            ),
            config={"response_mime_type": "application/json", "response_schema": NlpProcesserResponseSchema},
        )
        response = client.nlp_process(generate_config)
        result = NlpProcesserResponseSchema(summary=response.parsed.summary, tags=response.parsed.tags)

        # 結果をキャッシュに保存
        if self.cache_service:
            self.cache_service.set_nlp_result_cache(
                content=article_content.content,
                summary=result.summary,
                tags=result.tags,
            )
            logger.info("NLP result cached successfully")

        return result


class UrlScraper:
    def __init__(self, url: str, cache_service: CacheService | None = None) -> None:
        self.url = url
        self.cache_service = cache_service

    def extract_title_and_content(self) -> Article:
        # キャッシュから取得を試行
        if self.cache_service:
            cached_content = self.cache_service.get_content_cache(self.url)
            if cached_content:
                logger.info("Content found in cache for URL: %s", self.url[:50])
                return Article(
                    title=cached_content["title"],
                    content=cached_content["content"],
                )

        # キャッシュにない場合はスクレイピング実行
        logger.info("Scraping content from URL: %s", self.url[:50])
        try:
            res = requests.get(self.url, timeout=30)
            res.raise_for_status()  # HTTPエラーをチェック

            article_html = readability.Document(res.text)
            title = html2text.html2text(article_html.title()).strip()
            content = html2text.html2text(article_html.summary()).strip()

            # 結果をキャッシュに保存
            if self.cache_service:
                self.cache_service.set_content_cache(self.url, title, content)
                logger.info("Content cached for URL: %s", self.url[:50])

            return Article(title=title, content=content)

        except requests.RequestException:
            logger.exception("Failed to fetch URL %s", self.url)
            raise
        except Exception:
            logger.exception("Failed to extract content from URL %s", self.url)
            raise
