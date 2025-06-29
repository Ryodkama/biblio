from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.repository import Repository

# ドメインエンティティ 'Exercise' が存在すると仮定
# from src.services.exercise.domain.entities.exercise import Exercise, ExerciseId
from src.services.exercise.infrastructure.models.exercise import ExerciseModel


# デモンストレーション用のシンプルな Exercise エンティティのプレースホルダー
class Exercise:
    """Exerciseエンティティのプレースホルダー"""

    def __init__(
        self,
        exercise_id: str,
        name: str,
        description: str | None,
        duration: int,
        created_at: datetime,
    ) -> None:
        self.id = exercise_id
        self.name = name
        self.description = description
        self.duration = duration
        self.created_at = created_at

    def dict(self) -> dict[str, str | int | None]:
        """辞書形式でエンティティ情報を返す"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "duration": self.duration,
            "created_at": self.created_at.isoformat(),
        }


class ExerciseRepository(Repository[Exercise, ExerciseModel]):
    """Exerciseリポジトリ"""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ExerciseModel)

    async def find_by_name(self, name: str) -> Exercise | None:
        """名前でExerciseを検索する"""
        statement = select(self.model_class).where(self.model_class.name == name)
        result = await self.session.execute(statement)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    def _to_model(self, entity: Exercise) -> ExerciseModel:
        """エンティティをモデルに変換する"""
        return ExerciseModel(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            duration=entity.duration,
            created_at=entity.created_at,
        )

    def _to_entity(self, model: ExerciseModel) -> Exercise:
        """モデルをエンティティに変換する"""
        return Exercise(
            id=model.id,
            name=model.name,
            description=model.description,
            duration=model.duration,
            created_at=model.created_at,
        )
