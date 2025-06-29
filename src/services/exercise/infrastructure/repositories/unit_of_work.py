from collections.abc import Callable
from contextlib import AbstractAsyncContextManager  # AbstractAsyncContextManagerをインポート

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.unit_of_work import SqlAlchemyUnitOfWork
from src.services.exercise.infrastructure.repositories.exercise_repository import ExerciseRepository


class ExerciseUnitOfWork(SqlAlchemyUnitOfWork):
    """Exerciseサービス用のUnit of Work実装"""

    def __init__(
        self,
        session_factory: Callable[[], AbstractAsyncContextManager[AsyncSession]],  # 型ヒントを修正
    ) -> None:
        """データベースセッションファクトリを受け取る"""
        super().__init__(session_factory)
        # リポジトリを初期化 (これは__aenter__で設定される)
        self.exercises: ExerciseRepository | None = None

    async def __aenter__(self) -> "ExerciseUnitOfWork":
        await super().__aenter__()
        # セッションが利用可能になったらリポジトリを初期化
        self.exercises = ExerciseRepository(self.session)
        return self
