from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

T = TypeVar("T")
M = TypeVar("M", bound=DeclarativeBase)


class Repository(Generic[T, M]):
    """Generic repository pattern implementation."""

    def __init__(self, session: AsyncSession, model_class: type[M]) -> None:
        self.session = session
        self.model_class = model_class

    async def find_by_id(self, entity_id: str) -> T | None:
        statement = select(self.model_class).where(self.model_class.id == entity_id)
        result = await self.session.execute(statement)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    async def find_all(self) -> list[T]:
        statement = select(self.model_class)
        result = await self.session.execute(statement)
        models = result.scalars().all()
        return [self._to_entity(model) for model in models]

    async def save(self, entity: T) -> T:
        model = self._to_model(entity)
        self.session.add(model)
        await self.session.flush()
        return entity

    async def remove(self, entity: T) -> None:
        model = await self._get_model_by_id(self._get_id(entity))
        if model:
            await self.session.delete(model)
            await self.session.flush()

    async def _get_model_by_id(self, entity_id: str) -> M | None:
        statement = select(self.model_class).where(self.model_class.id == entity_id)
        result = await self.session.execute(statement)
        return result.scalars().first()

    def _get_id(self, entity: T) -> str:
        return entity.entity_id

    def _to_model(self, entity: T) -> M:
        """Convert domain entity to ORM model"""
        raise NotImplementedError

    def _to_entity(self, model: M) -> T:
        """Convert ORM model to domain entity"""
        raise NotImplementedError
