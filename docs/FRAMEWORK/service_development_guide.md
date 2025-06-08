# Biblio マイクロサービス開発ガイド

このドキュメントは、Biblio フレームワークを使用してマイクロサービスを開発するサービス開発者向けに、フレームワークの仕組み、新しいサービスの作成方法、および実装のガイドを提供します。

## 目次

1. [フレームワーク概要](#フレームワーク概要)
2. [主要コンポーネント](#主要コンポーネント)
3. [新しいサービスのセットアップ](#新しいサービスのセットアップ)
4. [サービスロジックの実装](#サービスロジックの実装)
5. [サービスの登録](#サービスの登録)
6. [サービスの実行とテスト](#サービスの実行とテスト)
7. [設定管理](#設定管理)
8. [データベースマイグレーション](#データベースマイグレーション)

## 1. フレームワーク概要

Biblio フレームワークは、Python と FastAPI をベースにしたマイクロサービス開発のための構造を提供します。サービスの登録と管理、設定のロード、API エンドポイントの定義、データベース統合などをサポートし、開発者がビジネスロジックに集中できるように設計されています。

## 2. 主要コンポーネント

Biblio フレームワークは以下の主要なコンポーネントで構成されています。

- **ServiceRegistry**: プロジェクト内のサービスを登録し、依存関係を管理します。サービスの起動順序の決定などに使用されます。
- **BibService**: すべてのマイクロサービスが継承する基底クラスです。設定の登録、ルーターの登録、サービスの初期化ロジックなどを提供します。
- **Server**: フレームワーク全体を起動し、登録されたサービスを初期化して、公開 API および内部 API サーバーを立ち上げます。
- **ConfigBase**: 型安全な設定管理のための基底クラスです。YAML ファイル、環境変数、コマンドライン引数など、複数のソースから設定を読み込み、検証する機能を提供します。

## 3. 新しいサービスのセットアップ

新しいマイクロサービスを作成するには、以下の手順でディレクトリ構造と基本ファイルを作成します。

### サービスディレクトリの作成

`src/services/` ディレクトリ配下に新しいサービス名のディレクトリを作成します。例えば、`new_service` という名前のサービスを作成する場合、`src/services/new_service/` というディレクトリを作成します。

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

### サービス設定ファイルの作成 (`config/service.yaml`)

サービス固有の設定を定義する YAML ファイルを作成します。

```yaml
name: new_service
public_enabled: true
internal_enabled: true
timeout: 60
log_level: info
dependencies: [] # 依存するサービスがあればここに記述

settings:
  description: "新しいサービスの説明"
  version: "1.0.0"

  # データベース設定 (例)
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

  # サービス固有のカスタム設定
  cache_enabled: true
  cache_ttl: 1800
```

## 4. サービスロジックの実装

### 設定クラスの実装 (`config.py`)

サービス固有の設定モデルと、`ConfigBase` を継承した設定管理クラスを実装します。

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
                pool_timeout: 30,
                pool_recycle: 1800,
            ),
        )

    @classmethod
    def validate(cls, config: NewServiceSettings) -> tuple[bool, list[str]]:
        """設定値を検証する"""
        errors = []

        # 設定値の検証ロジックをここに記述
        if config.cache_ttl <= 0:
            errors.append("cache_ttl must be greater than 0")

        return len(errors) == 0, errors

    @classmethod
    def get_model_class(cls) -> type[NewServiceSettings]:
        """設定モデルクラスを取得する"""
        return NewServiceSettings
```

### データベースモデルの実装 (`infrastructure/models/`)

SQLAlchemy を使用してデータベーステーブルに対応するモデルを定義します。

`infrastructure/models/models.py`:

```python
from sqlalchemy.ext.declarative import declarative_base

# Baseの定義
Base = declarative_base()
```

`infrastructure/models/entity.py` (例):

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

### データベース接続の実装 (`infrastructure/database/db.py`)

データベース接続を管理するファクトリクラスと、FastAPI の依存性注入で使用するセッションプロバイダーを実装します。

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
    # ここでは例としてsettingsから取得していますが、実際のサービス実装に合わせて調整してください
    service_config = request.app.state.config # BibServiceで登録されたサービス設定を取得
    db_settings = service_config.settings.database # サービス設定からデータベース設定を取得
    db = DatabaseFactory.get_database(db_settings)
    async with db.session() as session:
        yield session
```

### リポジトリとユニットオブワークの実装 (`infrastructure/repositories/`)

データアクセスロジックをカプセル化するリポジトリパターンと、トランザクション管理を行うユニットオブワークパターンを実装します。

`infrastructure/repositories/unit_of_work.py`:

```python
from collections.abc import Callable
from contextlib import AsyncContextManager

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.unit_of_work import SqlAlchemyUnitOfWork
# サービス固有のリポジトリをインポート
from src.services.new_service.infrastructure.repositories.entity_repository import EntityRepository

class NewServiceUnitOfWork(SqlAlchemyUnitOfWork):
    """NewService用のUnit of Work実装"""

    def __init__(self, session_factory: Callable[[], AsyncContextManager[AsyncSession]]) -> None:
        """データベースセッションファクトリを受け取る"""
        super().__init__(session_factory)
        # サービス固有のリポジトリを初期化
        self.entities = None # 初期化は__aenter__で行う

    async def __aenter__(self) -> "NewServiceUnitOfWork":
        await super().__aenter__()
        # セッションが利用可能になったらリポジトリを初期化
        self.entities = EntityRepository(self.session)
        return self
```

`infrastructure/repositories/entity_repository.py` (例):

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.repository import Repository
# ドメインエンティティとインフラストラクチャモデルをインポート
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

    # モデルとエンティティ間の変換メソッドを実装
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

### API エンドポイントの実装 (`interfaces/api/v1/`)

FastAPI を使用してサービスの公開 API および内部 API エンドポイントを定義します。

`interfaces/api/v1/endpoints.py` (公開 API 例):

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

# データベースセッションプロバイダーとリポジトリをインポート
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
    # エンティティを辞書形式に変換して返す (Pydanticモデルの.dict()を使用)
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
    # エンティティを辞書形式に変換して返す
    return entity.dict()
```

`interfaces/api/v1/internal/internal_endpoints.py` (内部 API 例):

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

# データベースセッションプロバイダーをインポート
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
    # 統計情報を生成するロジックをここに記述
    return {"total_entities": 0, "active_entities": 0}
```

## 5. サービスの登録 (`server.py`)

`BibService` を継承したサービスクラスを作成し、`@register_service` デコレータを使用してサービスレジストリに登録します。`initialize_service` メソッドで設定クラスと API ルーターを登録します。

```python
import asyncio
import logging
from asyncio import Task

from modules.framework.src.service_registry.registry import register_service
from modules.framework.src.service_registry.service import BibService

# サービス固有の設定クラスをインポート
from src.services.new_service.config import NewServiceConfig, NewServiceSettings
# データベース初期化関数をインポート
from src.services.new_service.infrastructure.database.db import startup_db_client

logger = logging.getLogger(__name__)

@register_service
class NewService(BibService[NewServiceSettings]):
    """新しいサービスの実装"""

    # クラス変数 (必要に応じてデータベース初期化タスクなどを保持)
    _db_init_task: Task | None = None

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービスの初期化処理"""
        logger.debug("Initializing NewService with settings: %s", settings)

        # 設定クラスを登録
        cls.register_config_class(NewServiceConfig)

        # 公開ルーターを登録 (モジュールパスを指定)
        cls.register_public_routers([
            "src.services.new_service.interfaces.api.v1.endpoints:public_router",
        ])

        # 内部ルーターを登録 (モジュールパスを指定)
        cls.register_internal_routers([
            "src.services.new_service.interfaces.api.v1.internal.internal_endpoints:router",
        ])

        # 登録されたサービス設定を取得
        service_config = cls.get_service_config()
        logger.debug("Service config: %s", service_config)

        # データベース設定情報をログに出力 (例)
        logger.debug("Database config: %s:%s/%s",
                   service_config.database.host,
                   service_config.database.port,
                   service_config.database.database)

        # データベース初期化処理を非同期タスクとして実行 (必要に応じて)
        cls._db_init_task = asyncio.create_task(
            startup_db_client(service_config.database)
        )

        logger.info("NewService initialized successfully")

    # 必要に応じて、サービスのシャットダウン処理などを追加
    # @classmethod
    # async def shutdown_service(cls) -> None:
    #     """サービスのシャットダウン処理"""
    #     logger.info("Shutting down NewService")
    #     # データベース接続のクローズなど
    #     if cls._db_init_task and not cls._db_init_task.done():
    #         cls._db_init_task.cancel()
    #     logger.info("NewService shut down successfully")
```

最後に、新しいサービスをメインのサービスリスト (`src/server/services.py`) に追加して、フレームワークがサービスを検出できるようにします。

`src/server/services.py`:

```python
# src/server/services.py

# サービスモジュールのリスト
SERVICES = [
    "src.services.article_collector.server",
    "src.services.new_service.server",  # 新しいサービスを追加
]

# 直接インポートするサービス (通常は空で良い)
IMPORTED_SERVICES = []
```

## 6. サービスの実行とテスト

フレームワークのコマンドラインインターフェース (`cmd.py`) を使用してサービスを起動できます。

```bash
# すべてのサービスを起動
python -m modules.framework.src.cmd server start

# 特定のサービスのみ起動
python -m modules.framework.src.cmd server start --service new_service

# 登録済みサービスの一覧表示
python -m modules.framework.src.cmd server list
```

サービスが起動したら、定義した API エンドポイントにアクセスしてテストできます。

## 7. 設定管理

Biblio フレームワークの設定は階層的に管理され、以下の優先順位で読み込まれます（上に行くほど優先度が高い）。

1. コマンドライン引数
2. 環境変数
3. YAML 設定ファイル (`config/service.yaml` など)
4. デフォルト値 (`ConfigBase.get_default()` で定義)

サービス内で設定値にアクセスするには、`BibService.get_service_config()` メソッドを使用します。

```python
# サービス実装内で設定にアクセスする例
service_config = self.get_service_config()
cache_ttl = service_config.settings.cache_ttl
```

## 8. データベースマイグレーション

データベーススキーマの変更は Alembic を使用して管理します。

### マイグレーション環境のセットアップ

新しいサービスディレクトリの `infrastructure/migration/` に Alembic の設定ファイルを配置します。既存のサービスのファイルを参考にしてください。

### マイグレーションスクリプトの作成

サービスディレクトリの `infrastructure/migration/` に移動し、以下のコマンドを実行して新しいマイグレーションスクリプトを自動生成します。

```bash
cd src/services/new_service/infrastructure/migration
alembic revision --autogenerate -m "新しいサービスの初期マイグレーション"
```

### マイグレーションの実行

生成されたマイグレーションスクリプトを確認した後、以下のコマンドでデータベースに適用します。

```bash
cd src/services/new_service/infrastructure/migration
alembic upgrade head
```

### マイグレーションの状態確認

現在のマイグレーションの状態を確認するには、以下のコマンドを使用します。

```bash
cd src/services/new_service/infrastructure/migration
alembic current
```

---

このガイドが、Biblio フレームワークを使ったマイクロサービス開発の一助となれば幸いです。より詳細な情報や特定のコンポーネントについては、各モジュールのソースコードや既存サービスの例を参照してください。
