

from pydantic import HttpUrl
from sqlalchemy.ext.asyncio import AsyncSession

# RSSフィードから取得したモデル
from src.services.article_collector.application.v1.services.rss_fetcher import RSSArticle

# ドメインモデル
from src.services.article_collector.domain.entities.base_article import (
    Article,
    ArticleSource,
    SourceId,
    Tag,
)

# リポジトリ
from src.services.article_collector.infrastructure.repositories.article_repository import (
    ArticleRepository,
    ArticleSourceRepository,
    TagRepository,
)


class ArticleService:
    """記事を保存するサービスクラス"""

    def __init__(self, session: AsyncSession) -> None:
        """
        初期化

        Args:
            session (AsyncSession): SQLAlchemy非同期セッション

        """
        self.session = session
        self.article_repository = ArticleRepository(session)
        self.source_repository = ArticleSourceRepository(session)
        self.tag_repository = TagRepository(session)

    def save_rss_articles(self,
                              rss_articles: list[RSSArticle],
                              source_name: str,
                              source_url: str) -> list[Article]:
        """
        RSSから取得した記事をドメインモデルのArticleに変換して保存

        Args:
            rss_articles (List[RSSArticle]): RSSから取得した記事リスト
            source_name (str): 情報ソース名
            source_url (str): 情報ソースURL

        Returns:
            List[Article]: 保存された記事オブジェクトのリスト

        """
        # 記事ソースを取得または作成
        source = self._get_or_create_source(source_name, source_url)

        saved_articles = []

        for rss_article in rss_articles:
            # URLが既に存在するか確認
            existing_article = self.article_repository.find_by_url(rss_article.url)

            if existing_article:
                # 既存の記事がある場合はスキップ
                saved_articles.append(existing_article)
                continue

            # RSSArticleをArticleドメインモデルに変換
            article = self._convert_to_domain_article(rss_article, source.id)

            # タグ処理
            # カテゴリをタグとして扱う場合
            if rss_article.category:
                tag_names = [rss_article.category]
                article = self._add_tags_to_article(article, tag_names)

            # 記事を保存
            self.article_repository.save_article(article)
            saved_articles.append(article)

        return saved_articles

    async def _get_or_create_source(self, name: str, url: str) -> ArticleSource:
        """
        記事ソースを取得または作成

        Args:
            name (str): ソース名
            url (str): ソースURL

        Returns:
            ArticleSource: 記事ソースオブジェクト

        """
        # 既存のソースを検索
        source = await self.source_repository.find_by_name(name)

        if not source:
            # 新しいソースを作成
            source = ArticleSource.create(
                name=name,
                url=HttpUrl(url),
                source_type="rss",
                config={},
            )
            # モデルに変換してセッションに追加
            source_model = self.source_repository._to_model(source)
            self.session.add(source_model)
            await self.session.commit()

            # 最新のエンティティを取得
            source = await self.source_repository.find_by_name(name)

        return source

    async def _add_tags_to_article(self, article: Article, tag_names: list[str]) -> Article:
        """
        記事にタグを追加

        Args:
            article (Article): 記事オブジェクト
            tag_names (List[str]): タグ名のリスト

        Returns:
            Article: 更新された記事オブジェクト

        """
        # 既存のタグを検索
        existing_tags = await self.tag_repository.find_by_names(tag_names)
        existing_tag_names = [tag.name for tag in existing_tags]

        # 存在しないタグを作成
        new_tag_names = [name for name in tag_names if name not in existing_tag_names]
        new_tags = []

        for name in new_tag_names:
            tag = Tag.create(name=name)
            tag_model = self.tag_repository._to_model(tag)
            self.session.add(tag_model)
            new_tags.append(tag)

        if new_tags:
            await self.session.commit()

            # 新しく作成したタグを再取得
            created_tags = await self.tag_repository.find_by_names(new_tag_names)
            all_tags = existing_tags + created_tags
        else:
            all_tags = existing_tags

        # 記事にタグIDを追加
        tag_ids = [tag.id for tag in all_tags]
        return article.add_tags(tag_ids)

    def _convert_to_domain_article(self, rss_article: RSSArticle, source_id: SourceId) -> Article:
        """
        RSSArticleをドメインモデルのArticleに変換

        Args:
            rss_article (RSSArticle): RSS記事
            source_id (SourceId): ソースID

        Returns:
            Article: ドメインモデルの記事

        """
        # 記事のコンテンツが無い場合は空文字列を設定
        content = rss_article.content if rss_article.content else ""

        # RSSArticleをArticleドメインモデルに変換
        article = Article.create(
            title=rss_article.title,
            content=content,
            url=HttpUrl(rss_article.url),
            published_at=rss_article.pubtime,
            source_id=source_id,
        )

        # サマリーを追加
        summary = self._generate_summary(content)
        if summary:
            article = article.add_summary(summary)

        return article

    def _generate_summary(self, content: str, max_length: int = 200) -> str | None:
        """
        コンテンツからサマリーを生成

        Args:
            content (str): 記事コンテンツ
            max_length (int): サマリーの最大長

        Returns:
            Optional[str]: 生成されたサマリー、またはNone

        """
        if not content:
            return None

        # 簡易的なサマリー生成
        summary = content.strip()
        if len(summary) > max_length:
            # 最後の単語が途切れないようにする
            summary = summary[:max_length].rsplit(" ", 1)[0] + "..."

        return summary
