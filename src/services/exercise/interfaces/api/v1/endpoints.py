import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

# データベースセッションプロバイダーとUnit of Workをインポート
from src.services.exercise.infrastructure.database.db import get_session

# Exerciseプレースホルダーエンティティをインポート
from src.services.exercise.infrastructure.repositories.exercise_repository import Exercise
from src.services.exercise.infrastructure.repositories.unit_of_work import ExerciseUnitOfWork

logger = logging.getLogger(__name__)


# リクエストおよびレスポンスモデルを定義
class ExerciseCreate(BaseModel):
    """エクササイズ作成リクエストモデル"""

    name: str
    description: str | None = None
    duration: int  # 分


class ExerciseResponse(BaseModel):
    """エクササイズレスポンスモデル"""

    id: str
    name: str
    description: str | None
    duration: int
    created_at: datetime

    class Config:
        from_attributes = True  # SQLAlchemyモデルからの変換を容易にするためにORMモードを有効化 (Pydantic v2)


# 公開APIルーター
public_router = APIRouter(tags=["exercise"])


@public_router.post("/exercises", response_model=ExerciseResponse)
async def create_exercise(
    exercise: ExerciseCreate,
    session: AsyncSession = Depends(get_session),
) -> ExerciseResponse:
    """新しいエクササイズを作成する"""
    uow = ExerciseUnitOfWork(lambda: session)  # セッションを使用してUoWを作成
    async with uow:
        # 同じ名前のエクササイズが既に存在するかチェック
        existing_exercise = await uow.exercises.find_by_name(exercise.name)
        if existing_exercise:
            raise HTTPException(
                status_code=400,
                detail="Exercise with this name already exists",
            )

        # 新しいExerciseエンティティを作成
        new_exercise = Exercise(
            id=str(uuid.uuid4()),
            name=exercise.name,
            description=exercise.description,
            duration=exercise.duration,
            created_at=datetime.now(tz=datetime.timezone.utc),
        )
        await uow.exercises.add(new_exercise)
        await uow.commit()  # トランザクションをコミット

    return new_exercise


@public_router.get("/exercises", response_model=list[ExerciseResponse])
async def get_exercises(
    session: AsyncSession = Depends(get_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
) -> list[ExerciseResponse]:
    """エクササイズの一覧を取得する"""
    uow = ExerciseUnitOfWork(lambda: session)  # セッションを使用してUoWを作成
    async with uow:
        logger.debug("Fetching exercises with skip=%d, limit=%d", skip, limit)
        exercises = await uow.exercises.find_all()

    # ExerciseエンティティのリストをExerciseResponseモデルのリストに変換
    return [ExerciseResponse.from_orm(exercise) for exercise in exercises]


@public_router.get("/exercises/{exercise_id}", response_model=ExerciseResponse)
async def get_exercise(
    exercise_id: str,
    session: AsyncSession = Depends(get_session),
) -> ExerciseResponse:
    """指定されたIDのエクササイズを取得する"""
    uow = ExerciseUnitOfWork(lambda: session)  # セッションを使用してUoWを作成
    async with uow:
        exercise = await uow.exercises.find_by_id(exercise_id)

    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    # ExerciseエンティティをExerciseResponseモデルに変換
    return ExerciseResponse.from_orm(exercise)
