from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import Mapped, mapped_column

from src.services.exercise.infrastructure.models.models import Base


class ExerciseModel(AsyncAttrs, Base):
    """Exerciseデータベースモデル"""

    __tablename__ = "exercises"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    duration: Mapped[int] = mapped_column(Integer, nullable=False)  # 期間(分)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
