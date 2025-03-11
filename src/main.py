from fastapi import FastAPI

from src.services.article_collector.interfaces.api.v1.article_routes import router

app = FastAPI()

# ルーターをアプリケーションに登録
app.include_router(router)
