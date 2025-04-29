# Biblio フレームワーク使用ガイド

## 概要

Biblio フレームワークは、Python を使用したマイクロサービスアーキテクチャを実装するためのフレームワークです。FastAPI をベースにしており、サービスの登録、設定の管理、API エンドポイントの提供などを効率的に行うための機能を提供します。

## 主要コンポーネント

1. **ServiceRegistry** - サービスの登録と依存関係の管理
2. **BibService** - マイクロサービスの基本クラス
3. **Server** - サーバーの設定と実行
4. **ConfigBase** - 設定の管理

## サーバーの起動方法

### コマンドライン引数

`cmd.py`を使用して、以下のようにサーバーを起動できます：

```bash
# サーバーの起動
python -m modules.framework.src.cmd server start

# 特定のサービスのみ起動
python -m modules.framework.src.cmd server start --service article_collector

# 公開サーバーのみ起動
python -m modules.framework.src.cmd server start --public --no-internal

# 内部サーバーのみ起動
python -m modules.framework.src.cmd server start --no-public --internal

# デバッグモードで起動
python -m modules.framework.src.cmd server start --debug

# ワーカー数の指定
python -m modules.framework.src.cmd server start --workers 4

# 設定ファイルを指定して起動
python -m modules.framework.src.cmd server start --config config/server.yaml
```

### 登録済みサービスの一覧表示

```bash
python -m modules.framework.src.cmd server list
```

## 新しいサービスの作成方法

実際の ArticleCollector サービスの実装を参考に、新しいサービスを作成する手順を説明します。

### 1. サービス構造の作成

新しいサービスは以下の構造に従って作成します：

```
src/services/new_service/
├── __init__.py
├── config/
│   └── service.yaml  # サービス設定
├── config.py         # 設定クラス
├── server.py         # サービス登録
├── domain/           # ドメインモデル
│   ├── entities/     # エンティティクラス
│   ├── models/       # ドメインモデル
│   └── repository/   # リポジトリインターフェース
├── application/      # アプリケーション層
│   └── v1/
│       ├── services/ # サービス実装
│       └── usecase/  # ユースケース実装
├── infrastructure/   # インフラストラクチャ層
│   ├── database/     # データベース接続
│   │   └── db.py     # DBファクトリ
│   ├── models/       # SQLAlchemyモデル
│   │   ├── models.py # ベースモデル
│   │   └── entity.py # エンティティモデル
│   ├── migration/    # マイグレーション
│   │   ├── env.py    # Alembic環境設定
│   │   └── versions/ # マイグレーションスクリプト
│   └── repositories/ # リポジトリ実装
│       └── unit_of_work.py # UoWパターン実装
└── interfaces/       # インターフェース層
    └── api/          # API定義
        └── v1/       # APIバージョン
            ├── endpoints.py       # 公開API
            └── internal/          # 内部API
                └── internal_endpoints.py
```

### 2. サービス設定ファイルの作成

`src/services/new_service/config/service.yaml`：

```yaml
name: new_service
public_enabled: true
internal_enabled: true
timeout: 60
log_level: info
dependencies: []

settings:
  description: "新しいサービスの説明"
  version: "1.0.0"

  # データベース設定
  database:
    host: localhost
    port: 3306
    user: root
    password: rootpassword
    database: new_service_db
    pool_size: 5
    max_overflow: 10
    pool_timeout: 30
    pool_recycle: 1800

  # サービス固有の設定
  cache_enabled: true
  cache_ttl: 1800
```

### 3. 設定クラスの実装

`src/services/new_service/config.py`：

```python
from pydantic import BaseModel, Field

from modules.framework.mysql.database import DatabaseConfig
from modules.framework.src.config.base import ConfigBase

class NewServiceSettings(BaseModel):
    """新しいサービスの設定モデル"""
    description: str = "新しいサービスの説明"
    version: str = "1.0.0"
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    # サービス固有の設定
    cache_enabled: bool = True
    cache_ttl: int = 1800

class NewServiceConfig(ConfigBase[NewServiceSettings]):
    """新しいサービスの設定クラス"""

    @classmethod
    def get_default(cls) -> NewServiceSettings:
        """デフォルト設定を取得する"""
        return NewServiceSettings(
            database=DatabaseConfig(
                host="localhost",
                port=3306,
                user="root",
                password="",
                database="new_service_db",
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=1800,
            ),
        )

    @classmethod
    def validate(cls, config: NewServiceSettings) -> tuple[bool, list[str]]:
        """設定値を検証する"""
        errors = []

        # 設定値の検証ロジック
        if config.cache_ttl <= 0:
            errors.append("cache_ttl must be greater than 0")

        return len(errors) == 0, errors

    @classmethod
    def get_model_class(cls) -> type[NewServiceSettings]:
        """設定モデルクラスを取得する"""
        return NewServiceSettings
```

### 4. データベースモデルの実装

`src/services/new_service/infrastructure/models/models.py`：

```python
from sqlalchemy.ext.declarative import declarative_base

# Baseの定義
Base = declarative_base()
```

`src/services/new_service/infrastructure/models/entity.py`：

```python
from datetime import datetime

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import Mapped, mapped_column

from src.services.new_service.infrastructure.models.models import Base

class EntityModel(AsyncAttrs, Base):
    __tablename__ = "entities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
```

### 5. データベース接続の実装

`src/services/new_service/infrastructure/database/db.py`：

```python
import logging
from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.database import Database, DatabaseConfig

logger = logging.getLogger(__name__)

class DatabaseFactory:
    """データベース接続を管理するファクトリクラス"""

    _instance: Database | None = None

    @classmethod
    def get_database(cls, settings: DatabaseConfig | None = None) -> Database:
        """データベースインスタンスを取得する"""
        if cls._instance is not None:
            return cls._instance

        # 設定が渡された場合は、その値を使用
        if settings is None:
            settings = DatabaseConfig()

        # インスタンスを作成
        cls._instance = Database(settings)
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """データベースインスタンスをリセット"""
        if cls._instance is not None:
            cls._instance = None

# FastAPI アプリケーション起動時に呼び出すイベントハンドラー
async def startup_db_client(settings: DatabaseConfig | None = None) -> None:
    """データベース接続の初期化"""
    try:
        # データベースインスタンスを取得
        db = DatabaseFactory.get_database(settings)
        logger.debug("Database connection initialized: %s:%s/%s",
                    db.config.host, db.config.port, db.config.database)
    except Exception:
        logger.exception("Database connection initialization failed")
        raise

# FastAPI 用セッションプロバイダー
async def get_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 用セッションプロバイダー"""
    # アプリケーションの状態から設定を取得
    settings = request.app.state.config.settings.get("database", {})
    db = DatabaseFactory.get_database(settings)
    async with db.session() as session:
        yield session
```

### 6. リポジトリとユニットオブワークの実装

`src/services/new_service/infrastructure/repositories/unit_of_work.py`：

```python
from collections.abc import Callable
from contextlib import AsyncContextManager

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.unit_of_work import SqlAlchemyUnitOfWork
from src.services.new_service.infrastructure.repositories.entity_repository import EntityRepository

class NewServiceUnitOfWork(SqlAlchemyUnitOfWork):
    """NewService用のUnit of Work実装"""

    def __init__(self, session_factory: Callable[[], AsyncContextManager[AsyncSession]]) -> None:
        """データベースセッションファクトリを受け取る"""
        super().__init__(session_factory)
        # リポジトリ初期化
        self.entities = None

    async def __aenter__(self) -> "NewServiceUnitOfWork":
        await super().__aenter__()
        # セッションが利用可能になったらリポジトリを初期化
        self.entities = EntityRepository(self.session)
        return self
```

`src/services/new_service/infrastructure/repositories/entity_repository.py`：

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.repository import Repository
from src.services.new_service.domain.entities.entity import Entity, EntityId
from src.services.new_service.infrastructure.models.entity import EntityModel

class EntityRepository(Repository[Entity, EntityModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, EntityModel)

    async def find_by_name(self, name: str) -> Entity | None:
        statement = select(self.model_class).where(self.model_class.name == name)
        result = await self.session.execute(statement)
        model = result.scalars().first()
        return self._to_entity(model) if model else None

    def _to_model(self, entity: Entity) -> EntityModel:
        return EntityModel(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            created_at=entity.created_at,
        )

    def _to_entity(self, model: EntityModel) -> Entity:
        return Entity(
            id=EntityId(model.id),
            name=model.name,
            description=model.description,
            created_at=model.created_at,
        )
```

### 7. API エンドポイントの実装

`src/services/new_service/interfaces/api/v1/endpoints.py`：

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.new_service.infrastructure.database.db import get_session
from src.services.new_service.infrastructure.repositories.entity_repository import EntityRepository

# 公開APIルーター
public_router = APIRouter(tags=["new_service"])

@public_router.get("/entities")
async def get_entities(
    session: AsyncSession = Depends(get_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    """エンティティ一覧を取得するエンドポイント"""
    repo = EntityRepository(session)
    entities = await repo.find_all(skip=skip, limit=limit)
    return {"entities": [entity.dict() for entity in entities]}

@public_router.get("/entities/{entity_id}")
async def get_entity(
    entity_id: str,
    session: AsyncSession = Depends(get_session),
):
    """特定のエンティティを取得するエンドポイント"""
    repo = EntityRepository(session)
    entity = await repo.find_by_id(entity_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return entity.dict()
```

`src/services/new_service/interfaces/api/v1/internal/internal_endpoints.py`：

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.new_service.infrastructure.database.db import get_session

# 内部APIルーター
router = APIRouter(tags=["new_service_internal"])

@router.get("/health")
async def health_check():
    """ヘルスチェックエンドポイント"""
    return {"status": "healthy"}

@router.get("/stats")
async def get_stats(
    session: AsyncSession = Depends(get_session),
):
    """統計情報取得エンドポイント"""
    # 統計情報を生成するロジック
    return {"total_entities": 0, "active_entities": 0}
```

### 8. サービスクラスの実装

`src/services/new_service/server.py`：

```python
import asyncio
import logging
from asyncio import Task

from modules.framework.src.service_registry.registry import register_service
from modules.framework.src.service_registry.service import BibService

# サービス固有の設定クラスをインポート
from src.services.new_service.config import NewServiceConfig, NewServiceSettings
from src.services.new_service.infrastructure.database.db import startup_db_client

logger = logging.getLogger(__name__)

@register_service
class NewService(BibService[NewServiceSettings]):
    """新しいサービスの実装"""

    # クラス変数
    _db_init_task: Task | None = None

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービスの初期化処理"""
        logger.debug("Initializing NewService with settings: %s", settings)

        # 設定クラスを登録
        cls.register_config_class(NewServiceConfig)

        # 公開ルーターを登録
        cls.register_public_routers([
            "src.services.new_service.interfaces.api.v1.endpoints:public_router",
        ])

        # 内部ルーターを登録
        cls.register_internal_routers([
            "src.services.new_service.interfaces.api.v1.internal.internal_endpoints:router",
        ])

        # 設定情報をログに出力
        service_config = cls.get_service_config()
        logger.debug("Service config: %s", service_config)

        # データベース設定情報をログに出力
        logger.debug("Database config: %s:%s/%s",
                   service_config.database.host,
                   service_config.database.port,
                   service_config.database.database)

        # データベース初期化
        cls._db_init_task = asyncio.create_task(
            startup_db_client(service_config.database)
        )

        logger.info("NewService initialized successfully")
```

### 9. サービスをメインの設定に登録

新しいサービスを`src/server/services.py`に登録して、メインのサーバー起動時に自動的に検出されるようにします：

```python
# src/server/services.py

# サービスモジュールのリスト
SERVICES = [
    "src.services.article_collector.server",
    "src.services.new_service.server",  # 新しいサービスを追加
]

# 直接インポートするサービス
IMPORTED_SERVICES = []
```

## マイグレーションの作成と実行

Alembic を使用してデータベースマイグレーションを管理する方法：

### 1. マイグレーションの初期化

新しいマイグレーションスクリプトを作成：

```bash
cd src/services/new_service/infrastructure/migration
alembic revision --autogenerate -m "Initial migration"
```

### 2. マイグレーションの実行

マイグレーションを実行してデータベーススキーマを更新：

```bash
cd src/services/new_service/infrastructure/migration
alembic upgrade head
```

### 3. マイグレーションの確認

現在のマイグレーションの状態を確認：

```bash
cd src/services/new_service/infrastructure/migration
alembic current
```

## 設定ファイルの扱い方

設定は階層的に管理され、優先順位は次のとおりです：

1. コマンドライン引数
2. 環境変数
3. YAML 設定ファイル
4. デフォルト値

### 設定の読み込み方法

```python
from modules.framework.src.config.base import ConfigBase
from src.services.new_service.config import NewServiceConfig

# YAMLから設定を読み込む
config = NewServiceConfig.from_yaml("config/service.yaml")

# 環境変数からの上書き (ENV_PREFIX_ がプレフィックス)
env_config = NewServiceConfig.from_env(prefix="ENV_PREFIX_")
config = NewServiceConfig._merge_configs(config, env_config)

# コマンドライン引数からの上書き
args_config = NewServiceConfig.from_args({"debug": True})
config = NewServiceConfig._merge_configs(config, args_config)

# 設定の検証
valid, errors = NewServiceConfig.validate(config)
if not valid:
    print("設定エラー:", errors)
```

## サービスレジストリの活用

サービスは`register_service`デコレータを使用して登録します。依存関係は自動的に検出され、正しい順序でサービスが初期化されます。

```python
from modules.framework.src.service_registry.registry import register_service, ServiceRegistry

# サービスの依存関係を取得
dependencies = ServiceRegistry.get_service_dependencies("new_service")

# 起動順序を取得
startup_order = ServiceRegistry.get_service_startup_order()

# すべてのサービスを取得
all_services = ServiceRegistry.get_all_services()
```

## まとめ

1. **ドメイン駆動設計**: ドメインモデルを中心に設計し、レイヤーを適切に分離する
2. **リポジトリパターン**: データアクセスをリポジトリクラスでカプセル化する
3. **ユニットオブワークパターン**: トランザクション管理を簡素化する
4. **依存性注入**: 依存関係を明示的に注入し、テスト容易性を高める
5. **バージョニング**: API はバージョンごとにディレクトリを分ける
6. **設定の分離**: 環境固有の設定は YAML または環境変数で管理する
7. **ロギング**: 適切なログレベルでログを出力する

このフレームワークを使用することで、マイクロサービスアーキテクチャを整理された方法で実装でき、個々のサービスの開発と管理が容易になります。
