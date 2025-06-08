import logging

import html2text
import readability
import requests

from src.services.nlp_processer.domain.entities.article import Article
from src.services.nlp_processer.domain.entities.gemini_config import GeminiConfig, NlpProcesserGenerateConfig, NlpProcesserResponseSchema
from src.services.nlp_processer.infrastructure.external_services.gemini.gemini_client import GeminiClient

logger = logging.getLogger(__name__)

class NlpProcessService:
    def __init__(self, gemini_config: GeminiConfig) -> None:
        self.nlp_processer_config = gemini_config

    def process_article(self, article_content: Article) -> NlpProcesserResponseSchema:
        client = GeminiClient(self.nlp_processer_config)
        generate_config = NlpProcesserGenerateConfig(
            content = (
                f"あなたは優秀なニュース記事のライターです。与えられた記事を参照し、"
                f"記事の要約(summary)と記事の分類をするためのタグ(tags)を考えてください。"
                f"出力の際は与えられたフォーマットに従って出力してください。\n"
                f"記事のタイトルは次のとおりです\n{article_content.title}\n"
                f"記事の本文は以下のとおりです。\n{article_content.content}"
            ),
            config= {
                "response_mime_type": "application/json",
                "response_schema": NlpProcesserResponseSchema},
        )
        response = client.nlp_process(generate_config)
        return NlpProcesserResponseSchema(summary=response.parsed.summary, tags=response.parsed.tags)

class UrlScraper:
    def __init__(self, url: str) -> None:
        self.url = url

    def extract_title_and_content(self) -> Article:
        res = requests.get(self.url, timeout=30)
        article_html = readability.Document(res.text)
        title = html2text.html2text(article_html.title())
        content = html2text.html2text(article_html.summary())
        return Article(
            title=title,
            content = content,
        )

