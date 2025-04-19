import abc
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager as AsyncContextManager

from sqlalchemy.ext.asyncio import AsyncSession


class UnitOfWork(abc.ABC):
    """Unit of Work パターンの抽象基底クラス.

    トランザクション管理とリポジトリの取得を担当
    """

    @abc.abstractmethod
    async def __aenter__(self) -> "UnitOfWork":
        raise NotImplementedError

    @abc.abstractmethod
    async def __aexit__(self, exc_type: object, exc_val: BaseException | None, exc_tb: object) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    async def commit(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    async def rollback(self) -> None:
        raise NotImplementedError


class SqlAlchemyUnitOfWork(UnitOfWork):
    """SQLAlchemy を使用した Unit of Work 実装"""

    def __init__(self, session_factory: Callable[[], AsyncContextManager[AsyncSession]]) -> None:
        self.session_factory = session_factory
        self.session = None

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self.session_cm = self.session_factory()
        self.session = await self.session_cm.__aenter__()
        return self

    async def __aexit__(self, exc_type: object, exc_val: BaseException | None, exc_tb: object) -> None:
        if exc_type:
            await self.rollback()
        await self.session_cm.__aexit__(exc_type, exc_val, exc_tb)
        self.session = None

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()
