from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from modules.framework.mysql.repository import Repository

# Import domain models
from src.services.article_collector.domain.entities.base_article import Article, ArticleId, ArticleSource, SourceId, Tag, TagId
from src.services.article_collector.infrastructure.models.article import ArticleModel, ArticleSourceModel, TagModel


class ArticleRepository(Repository[Article, ArticleModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ArticleModel)

    async def find_by_url(self, url: str) -> Article | None:
        statement = select(self.model_class).where(self.model_class.url == url)
        result = await self.session.execute(statement)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_by_source_id(self, source_id: SourceId) -> list[Article]:
        statement = select(self.model_class).where(self.model_class.source_id == source_id).options(selectinload(self.model_class.tags))
        result = await self.session.execute(statement)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]

    async def save_article(self, article: Article) -> None:
        """記事を保存する"""
        model = self._to_model(article)
        self.session.add(model)
        await self.session.commit()

    async def find_all(self) -> list[Article]:
        statement = select(self.model_class).options(selectinload(self.model_class.tags))
        result = await self.session.execute(statement)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]

    def _to_model(self, entity: Article) -> ArticleModel:
        return ArticleModel(
            id=entity.id,
            title=entity.title,
            content=entity.content,
            url=str(entity.url),
            published_at=entity.published_at,
            source_id=entity.source_id,
            summary=entity.summary,
            vector_embedding=entity.vector_embedding,
            created_at=entity.created_at,
        )

    def _to_entity(self, model: ArticleModel) -> Article:
        return Article(
            id=ArticleId(model.id),
            title=model.title,
            content=model.content,
            url=model.url,
            published_at=model.published_at,
            source_id=SourceId(model.source_id),
            summary=model.summary,
            tags=[TagId(tag.id) for tag in model.tags],
            vector_embedding=model.vector_embedding,
            created_at=model.created_at,
        )


class ArticleSourceRepository(Repository[ArticleSource, ArticleSourceModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ArticleSourceModel)

    async def find_by_name(self, name: str) -> ArticleSource | None:
        statement = select(self.model_class).where(self.model_class.name == name)
        result = await self.session.execute(statement)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    def _to_model(self, entity: ArticleSource) -> ArticleSourceModel:
        return ArticleSourceModel(
            id=entity.id,
            name=entity.name,
            url=str(entity.url),
            type=entity.type,
            config=entity.config,
            created_at=entity.created_at,
        )

    def _to_entity(self, model: ArticleSourceModel) -> ArticleSource:
        return ArticleSource(
            id=SourceId(model.id),
            name=model.name,
            url=model.url,
            type=model.type,
            config=model.config,
            created_at=model.created_at,
        )


class TagRepository(Repository[Tag, TagModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, TagModel)

    async def find_by_name(self, name: str) -> Tag | None:
        statement = select(self.model_class).where(self.model_class.name == name)
        result = await self.session.execute(statement)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_by_names(self, names: list[str]) -> list[Tag]:
        statement = select(self.model_class).where(self.model_class.name.in_(names))
        result = await self.session.execute(statement)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]

    def _to_model(self, entity: Tag) -> TagModel:
        return TagModel(
            id=entity.id,
            name=entity.name,
        )

    def _to_entity(self, model: TagModel) -> Tag:
        return Tag(
            id=TagId(model.id),
            name=model.name,
        )
