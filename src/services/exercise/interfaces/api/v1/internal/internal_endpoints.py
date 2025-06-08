from fastapi import APIRouter

# 内部APIルーター
router = APIRouter(tags=["exercise_internal"])


@router.get("/health")
async def health_check() -> dict:
    """ヘルスチェックエンドポイント"""
    return {"status": "healthy"}
