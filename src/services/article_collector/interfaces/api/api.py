from fastapi import APIRouter

# メインAPIルーター
# 注意: このファイルが存在する場合、フレームワークはこれを優先的に使用します
# APIバージョンやその他のルーターをここでインポートしてマウントできます
from src.services.article_collector.interfaces.api.v1.article_routes import router as article_router_v1

app = APIRouter()

app.include_router(article_router_v1, prefix="/v1")
