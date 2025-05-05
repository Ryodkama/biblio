# Biblio フレームワーク学習チュートリアル: Exercise サービス

このドキュメントは、Biblio マイクロサービスフレームワークの学習を始める開発者向けに、サンプルとして提供されている `exercise` サービスを題材としたチュートリアルです。`exercise` サービスの構造と実装を理解することで、フレームワークの主要な概念とマイクロサービス開発の基本的な流れを学ぶことができます。

## 目次

1. [はじめに](#1-はじめに)
2. [フレームワークの簡単な復習](#2-フレームワークの簡単な復習)
3. [Exercise サービスの構造](#3-exercise-サービスの構造)
4. [サービスの設定](#4-サービスの設定)
5. [データモデルとデータベース操作](#5-データモデルとデータベース操作)
6. [API エンドポイント](#6-api-エンドポイント)
7. [サービスの登録と起動](#7-サービスの登録と起動)
8. [さらに学ぶために](#8-さらに学ぶために)

## 1. はじめに

`exercise` サービスは、エクササイズの情報を管理するためのシンプルなマイクロサービスです。このサービスは、Biblio フレームワークの以下の主要な要素をデモンストレーションするために設計されています。

- サービス構造とファイル構成
- 設定管理 (`ConfigBase`)
- データベース統合 (MySQL, SQLAlchemy, リポジトリパターン, Unit of Work)
- API エンドポイントの定義 (FastAPI)
- サービスレジストリへの登録 (`BibService`, `@register_service`)

このチュートリアルを通じて、`exercise` サービスのコードを読み解きながら、Biblio フレームワークを使った開発の基本を習得しましょう。

## 2. フレームワークの簡単な復習

Biblio フレームワークは、マイクロサービスを構築するための基盤を提供します。主要なコンポーネントには以下のようなものがあります。

- **ServiceRegistry**: サービスを管理し、依存関係を解決します。
- **BibService**: 各マイクロサービスが継承するベースクラスで、共通の機能を提供します。
- **ConfigBase**: 型安全な設定をロード・検証します。
- **Server**: サービスを起動し、API を公開します。

フレームワークのより詳細な仕組みについては、`docs/FRAMEWORK/service_development_guide.md` を参照してください。

## 3. Exercise サービスの構造

`src/services/exercise/` ディレクトリ以下に、`exercise` サービスのコードが配置されています。その構造は以下のようになっています。

```
src/services/exercise/
├── __init__.py
├── config/
│   ├── __init__.py
│   └── service.yaml  # サービス設定ファイル
├── config.py         # 設定クラスの実装
├── server.py         # サービスの登録と初期化
├── domain/           # ドメイン層
│   ├── __init__.py
│   ├── entities/     # エンティティクラス (今回はシンプルなクラスをプレースホルダーとして使用)
│   │   └── __init__.py
│   ├── models/       # ドメインモデル (今回は使用していません)
│   │   └── __init__.py
│   └── repository/   # リポジトリインターフェース (今回は使用していません)
│       └── __init__.py
├── application/      # アプリケーション層 (ビジネスロジック)
│   ├── __init__.py
│   └── v1/
│       ├── __init__.py
│       ├── services/ # アプリケーションサービス (今回はシンプルな実装のため使用していません)
│       │   └── __init__.py
│       └── usecase/  # ユースケース (今回はシンプルな実装のため使用していません)
│           └── __init__.py
├── infrastructure/   # インフラストラクチャ層 (永続化、外部サービスなど)
│   ├── __init__.py
│   ├── database/     # データベース関連
│   │   ├── __init__.py
│   │   └── db.py     # データベース接続ファクトリとセッションプロバイダー
│   ├── models/       # SQLAlchemy モデル
│   │   ├── __init__.py
│   │   ├── exercise.py # Exercise モデル
│   │   └── models.py # ベースモデル
│   ├── migration/    # データベースマイグレーション (Alembic)
│   │   └── __init__.py
│   └── repositories/ # リポジトリ実装
│       ├── __init__.py
│       ├── exercise_repository.py # Exercise リポジトリ実装
│       └── unit_of_work.py # Unit of Work 実装
└── interfaces/       # インターフェース層 (API, ハンドラなど)
    ├── __init__.py
    └── api/          # API 定義
        ├── __init__.py
        └── v1/       # API バージョン 1
            ├── __init__.py
            ├── endpoints.py       # 公開 API エンドポイント
            └── internal/          # 内部 API
                ├── __init__.py
                └── internal_endpoints.py # 内部 API エンドポイント (ヘルスチェック)
```

この構造は、クリーンアーキテクチャやヘキサゴナルアーキテクチャのようなレイヤードアーキテクチャパターンに基づいています。各層が明確な責務を持ち、依存関係が内側に向かうように設計されています。

## 4. サービスの設定

サービスの振る舞いは、設定ファイルと設定クラスによって管理されます。

### `config/service.yaml`

このファイルは、サービスの基本的な情報（名前、有効化設定、タイムアウト、ログレベル、依存関係）と、サービス固有の詳細設定を YAML 形式で定義します。

```yaml
name: exercise
public_enabled: true # 公開APIを有効にするか
internal_enabled: true # 内部APIを有効にするか
timeout: 60
log_level: info
dependencies: [] # 依存するサービスがあればここに記述

settings:
  description: "デモ用のサンプルエクササイズサービス"
  version: "1.0.0"

  database: # データベース接続設定
    host: localhost
    port: 3306
    user: root
    password: rootpassword
    database: exercise_db
    pool_size: 5
    max_overflow: 10
    pool_timeout: 30
    pool_recycle: 1800

  # サービス固有のカスタム設定
  default_duration: 30 # 分
```

### `config.py`

このファイルでは、`service.yaml` で定義された設定をロードし、型検証を行うための設定クラスを実装します。`ExerciseServiceSettings` は Pydantic モデルとして設定項目のスキーマを定義し、`ExerciseServiceConfig` は `ConfigBase` を継承して設定のロードと検証ロジックを提供します。

```python
from pydantic import BaseModel, Field

from modules.framework.mysql.database import DatabaseConfig
from modules.framework.src.config.base import ConfigBase


class ExerciseServiceSettings(BaseModel):
    """エクササイズサービス設定モデル"""

    description: str = "デモ用のサンプルエクササイズサービス"
    version: str = "1.0.0"
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    # サービス固有の設定
    default_duration: int = 30  # 分


class ExerciseServiceConfig(ConfigBase[ExerciseServiceSettings]):
    """エクササイズサービス設定クラス"""

    @classmethod
    def get_default(cls) -> ExerciseServiceSettings:
        """デフォルト設定を取得する"""
        return ExerciseServiceSettings(
            database=DatabaseConfig(
                host="localhost",
                port=3306,
                user="root",
                password="",
                database="exercise_db",
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=1800,
            ),
            default_duration=30,
        )

    @classmethod
    def validate(cls, config: ExerciseServiceSettings) -> tuple[bool, list[str]]:
        """設定値を検証する"""
        errors = []

        if config.default_duration <= 0:
            errors.append("default_duration must be greater than 0")

        return len(errors) == 0, errors

    @classmethod
    def get_model_class(cls) -> type[ExerciseServiceSettings]:
        """設定モデルクラスを取得する"""
        return ExerciseServiceSettings
```

サービス起動時に、フレームワークは `service.yaml` から設定を読み込み、環境変数やコマンドライン引数で上書きし、この設定クラスを使って検証します。サービス実装内では、`BibService.get_service_config()` メソッドを通じて設定値にアクセスできます。

## 5. データモデルとデータベース操作

`exercise` サービスは MySQL データベースを使用してエクササイズ情報を永続化します。

### SQLAlchemy モデル (`infrastructure/models/`)

`infrastructure/models/models.py` で SQLAlchemy のベースが定義され、`infrastructure/models/exercise.py` で `exercises` テーブルに対応する `ExerciseModel` が定義されています。

```python
# infrastructure/models/models.py
from sqlalchemy.ext.declarative import declarative_base

# Baseの定義
Base = declarative_base()
```

```python
# infrastructure/models/exercise.py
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
```

### データベース接続 (`infrastructure/database/db.py`)

`infrastructure/database/db.py` では、データベース接続を管理する `DatabaseFactory` と、FastAPI の依存性注入で使用される `get_session` 関数が実装されています。`startup_db_client` 関数は、サービス起動時にデータベース接続を初期化するために使用されます。

```python
import logging
from collections.abc import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.database import Database, DatabaseConfig

# サービスのconfigをインポートしてデータベース設定にアクセス
from src.services.exercise.config import ExerciseServiceSettings

logger = logging.getLogger(__name__)


class DatabaseFactory:
    """データベース接続ファクトリクラス"""

    _instance: Database | None = None

    @classmethod
    def get_database(cls, settings: DatabaseConfig | None = None) -> Database:
        """データベースインスタンスを取得する"""
        if cls._instance is not None:
            return cls._instance

        if settings is None:
            # 設定が提供されない場合のデフォルト設定へのフォールバック
            # 実際には、設定はサービスconfigから取得されるべき
            settings = DatabaseConfig()
            logger.warning(
                "Database settings not provided to DatabaseFactory. Using default.",
            )

        # インスタンスを作成
        cls._instance = Database(settings)
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """データベースインスタンスをリセットする"""
        if cls._instance is not None:
            cls._instance = None


# アプリケーション起動時に呼び出されるイベントハンドラ
async def startup_db_client(settings: DatabaseConfig | None = None) -> None:
    """データベース接続を初期化する"""
    try:
        # データベースインスタンスを取得
        db = DatabaseFactory.get_database(settings)
        logger.debug(
            "Database connection initialized: %s:%s/%s",
            db.config.host,
            db.config.port,
            db.config.database,
        )
    except Exception:
        logger.exception("Database connection initialization failed")
        raise


# FastAPI用セッションプロバイダー
async def get_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    """FastAPI用セッションプロバイダー"""
    # アプリケーションの状態からサービスconfigを取得
    service_config: ExerciseServiceSettings = request.app.state.config.settings
    db_settings = service_config.database  # サービスconfigからデータベース設定を取得
    db = DatabaseFactory.get_database(db_settings)
    async with db.session() as session:
        yield session
```

### リポジトリと Unit of Work (`infrastructure/repositories/`)

データアクセスロジックはリポジトリパターン (`ExerciseRepository`) を通じて抽象化され、トランザクション管理は Unit of Work パターン (`ExerciseUnitOfWork`) を通じて行われます。

```python
# infrastructure/repositories/exercise_repository.py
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
```

```python
# infrastructure/repositories/unit_of_work.py
from collections.abc import Callable
from contextlib import AsyncContextManager

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.unit_of_work import SqlAlchemyUnitOfWork

# サービスのrepositoryをインポート
from src.services.exercise.infrastructure.repositories.exercise_repository import ExerciseRepository


class ExerciseUnitOfWork(SqlAlchemyUnitOfWork):
    """Exerciseサービス用のUnit of Work実装"""

    def __init__(
        self, session_factory: Callable[[], AsyncContextManager[AsyncSession]],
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
```

## 6. API エンドポイント

`exercise` サービスは FastAPI を使用して API エンドポイントを定義しています。

### 公開 API (`interfaces/api/v1/endpoints.py`)

公開 API は、エクササイズの作成、一覧取得、詳細取得のエンドポイントを提供します。

```python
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
        orm_mode = True  # SQLAlchemyモデルからの変換を容易にするためにORMモードを有効化


# 公開APIルーター
public_router = APIRouter(tags=["exercise"])


@public_router.post("/exercises", response_model=ExerciseResponse)
async def create_exercise(
    exercise: ExerciseCreate,
    session: AsyncSession = Depends(get_session),
):
    """新しいエクササイズを作成する"""
    uow = ExerciseUnitOfWork(lambda: session)  # セッションを使用してUoWを作成
    async with uow:
        # 同じ名前のエクササイズが既に存在するかチェック
        existing_exercise = await uow.exercises.find_by_name(exercise.name)
        if existing_exercise:
            raise HTTPException(
                status_code=400, detail="Exercise with this name already exists",
            )

        # 新しいExerciseエンティティを作成
        new_exercise = Exercise(
            id=str(uuid.uuid4()),
            name=exercise.name,
            description=exercise.description,
            duration=exercise.duration,
            created_at=datetime.now(),
        )
        await uow.exercises.add(new_exercise)
        await uow.commit()  # トランザクションをコミット

    return new_exercise


@public_router.get("/exercises", response_model=list[ExerciseResponse])
async def get_exercises(
    session: AsyncSession = Depends(get_session),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    """エクササイズの一覧を取得する"""
    uow = ExerciseUnitOfWork(lambda: session)  # セッションを使用してUoWを作成
    async with uow:
        exercises = await uow.exercises.find_all(skip=skip, limit=limit)

    # ExerciseエンティティのリストをExerciseResponseモデルのリストに変換
    return [ExerciseResponse.from_orm(exercise) for exercise in exercises]


@public_router.get("/exercises/{exercise_id}", response_model=ExerciseResponse)
async def get_exercise(
    exercise_id: str,
    session: AsyncSession = Depends(get_session),
):
    """指定されたIDのエクササイズを取得する"""
    uow = ExerciseUnitOfWork(lambda: session)  # セッションを使用してUoWを作成
    async with uow:
        exercise = await uow.exercises.find_by_id(exercise_id)

    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    # ExerciseエンティティをExerciseResponseモデルに変換
    return ExerciseResponse.from_orm(exercise)
```

### 内部 API (`interfaces/api/v1/internal/internal_endpoints.py`)

内部 API は、サービスの状態確認のためのシンプルなヘルスチェックエンドポイントを提供します。

```python
from fastapi import APIRouter

# 内部APIルーター
router = APIRouter(tags=["exercise_internal"])


@router.get("/health")
async def health_check():
    """ヘルスチェックエンドポイント"""
    return {"status": "healthy"}
```

## 7. サービスの登録と起動

新しいサービスをフレームワークに認識させるには、`BibService` を継承したサービスクラスを作成し、`@register_service` デコレータを付けます。そして、そのサービスクラスをメインのサービスリストに登録します。

### `server.py`

`src/services/exercise/server.py` では、`ExerciseService` クラスが定義され、設定クラスと API ルーターが登録されています。また、データベース接続の初期化もここで行われます。

```python
import asyncio
import logging
from asyncio import Task

from modules.framework.src.service_registry.registry import register_service
from modules.framework.src.service_registry.service import BibService

# サービスのconfigクラスとsettingsモデルをインポート
from src.services.exercise.config import ExerciseServiceConfig, ExerciseServiceSettings

# データベース初期化関数をインポート
from src.services.exercise.infrastructure.database.db import startup_db_client

logger = logging.getLogger(__name__)


@register_service
class ExerciseService(BibService[ExerciseServiceSettings]):
    """エクササイズサービス実装"""

    # データベース初期化タスクを保持するためのクラス変数
    _db_init_task: Task | None = None

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービス初期化ロジック"""
        logger.debug("Initializing ExerciseService with settings: %s", settings)

        # configクラスを登録
        cls.register_config_class(ExerciseServiceConfig)

        # 公開ルーターを登録 (モジュールパスを指定)
        cls.register_public_routers([
            "src.services.exercise.interfaces.api.v1.endpoints:public_router",
        ])

        # 内部ルーターを登録 (モジュールパスを指定)
        cls.register_internal_routers([
            "src.services.exercise.interfaces.api.v1.internal.internal_endpoints:router",
        ])

        # 登録されたサービスconfigを取得
        service_config = cls.get_service_config()
        logger.debug("Service config: %s", service_config)

        # データベースconfig情報をログ出力 (例)
        logger.debug(
            "Database config: %s:%s/%s",
            service_config.database.host,
            service_config.database.port,
            service_config.database.database,
        )

        # データベース初期化処理を非同期タスクとして実行 (必要に応じて)
        cls._db_init_task = asyncio.create_task(
            startup_db_client(service_config.database),
        )

        logger.info("ExerciseService initialized successfully")

    # 必要に応じて、シャットダウンメソッドを追加
    # @classmethod
    # async def shutdown_service(cls) -> None:
    #     """サービスシャットダウンロジック"""
    #     logger.info("Shutting down ExerciseService")
    #     # データベース接続のクローズやその他のクリーンアップ処理
    #     if cls._db_init_task and not cls._db_init_task.done():
    #         cls._db_init_task.cancel()
    #     logger.info("ExerciseService shut down successfully")
```

### メインサービスリストへの追加 (`src/server/services.py`)

フレームワークが `exercise` サービスを検出できるように、`src/server/services.py` の `SERVICES` リストにサービスモジュールのパスを追加します。

```python
# src/server/services.py

# サービスの自動検出用モジュール
SERVICES = [
    "src.services.article_collector.server",
    "src.services.exercise.server",  # Add the new exercise service
]

# 既にインポート済みのサービス(手動登録用)
IMPORTED_SERVICES = []
```

### データベースマイグレーションの実行

サービスを起動する前に、データベーススキーマを準備する必要があります。Alembic を使用してマイグレーションを実行します。

1. `src/services/exercise/infrastructure/migration/` ディレクトリを作成し、既存のサービスのマイグレーションディレクトリ (`src/services/article_collector/infrastructure/migration/`) から `alembic.ini`, `env.py`, `script.py.mako` をコピーします。
2. 以下のコマンドを実行して、新しいマイグレーションスクリプトを自動生成します。

```bash
cd src/services/exercise/infrastructure/migration
alembic revision --autogenerate -m "create exercises table"
```

3. 生成されたマイグレーションスクリプト (`versions/` ディレクトリに作成されます) を確認します。
4. 以下のコマンドを実行して、データベースにテーブルを作成します。

```bash
cd src/services/exercise/infrastructure/migration
alembic upgrade head
```

### サービスの起動

マイグレーションが完了したら、以下のコマンドで `exercise` サービスを起動できます。

```bash
python -m modules.framework.src.cmd server start --service exercise
```

サービスが起動したら、公開 API エンドポイント (`/exercises`) にアクセスして動作を確認できます。例えば、`curl` コマンドやブラウザ、API クライアントなどを使用します。

**エクササイズの作成 (POST /exercises)**

```bash
curl -X POST http://localhost:8000/exercises \
-H "Content-Type: application/json" \
-d '{"name": "Push-ups", "description": "Standard push-ups", "duration": 15}'
```

**エクササイズの一覧取得 (GET /exercises)**

```bash
curl http://localhost:8000/exercises
```

**特定の EXTRACT の取得 (GET /exercises/{exercise_id})**

上記の作成リクエストのレスポンスで返される `id` を使用します。

```bash
curl http://localhost:8000/exercises/YOUR_EXERCISE_ID
```

## 8. さらに学ぶために

`exercise` サービスはシンプルな例ですが、ここからさらに機能を拡張することで、フレームワークの様々な側面を学ぶことができます。

- **ビジネスロジックの追加**: `application/v1/services/` や `application/v1/usecase/` ディレクトリに、より複雑なビジネスロジックを実装してみましょう。
- **新しい API エンドポイントの追加**: エクササイズの更新や削除のエンドポイントを追加してみましょう。
- **テストの作成**: `tests/services/exercise/` ディレクトリに、サービスの単体テストや結合テストを作成してみましょう。
- **依存関係の定義**: 他のサービスに依存するサービスを作成し、`config/service.yaml` の `dependencies` フィールドを定義してみましょう。
- **設定オプションの追加**: サービス固有の新しい設定オプションを追加し、`config.py` と `config/service.yaml` を更新してみましょう。

### 9. テストの作成 (pytest と mock)

マイクロサービスの品質を保証するためには、テストが不可欠です。ここでは、`exercise` サービスの API エンドポイントを例に、Python のテストフレームワークである `pytest` と、依存関係を置き換えるための `unittest.mock` (および `pytest-mock`) の基本的な利用方法を学びます。

#### なぜテストを書くのか？

- **品質保証**: コードが期待通りに動作することを確認します。
- **リファクタリングの安全性**: コードを変更しても既存の機能が壊れていないことを保証します。
- **ドキュメンテーション**: テストコードは、そのコードがどのように使われるべきかを示す良い例となります。
- **開発速度の向上**: 変更によるデグレを早期に発見し、デバッグ時間を短縮します。

#### pytest の基本

`pytest` は、シンプルで拡張性の高い Python のテストフレームワークです。

- テストファイルは `test_` または `_test` で始まる名前を付けます (例: `test_endpoints.py`)。
- テスト関数は `test_` で始まる名前を付けます (例: `test_create_exercise_success`)。
- アサーションには Python 標準の `assert` キーワードを使用します。

#### FastAPI アプリケーションのテスト (`TestClient`)

FastAPI は、テストのために `TestClient` を提供しています。これを使用すると、実際に HTTP リクエストを送信することなく、アプリケーションのエンドポイントをテストできます。

```python
from fastapi.testclient import TestClient
from src.services.exercise.interfaces.api.v1.endpoints import public_router

client = TestClient(public_router)

def test_health_check():
    response = client.get("/internal/health") # internal_endpoints.py のルーターをインポートしてテストすることも可能
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
```

#### 依存関係のモック化 (`unittest.mock`, `pytest-mock`)

API エンドポイントのテストでは、通常、データベースや外部サービスなどの依存関係をモック化します。これにより、テストを高速かつ独立して実行できます。

- `unittest.mock.MagicMock`: 呼び出し可能で、属性アクセスやメソッド呼び出しを記録できる柔軟なモックオブジェクトを作成します。
- `unittest.mock.AsyncMock`: 非同期関数やメソッドのモックに使用します。`await` 可能なモックを作成できます。
- `pytest-mock` (`mocker` フィクスチャ): `unittest.mock` の機能に加えて、テスト関数やフィクスチャのスコープに応じた自動的なモックのクリーンアップを提供します。`mocker.patch()` は、指定したオブジェクトや関数をモックに置き換えるためによく使用されます。

`exercise` サービスの API エンドポイントは `ExerciseUnitOfWork` を使用してデータベース操作を行います。テストでは、この `ExerciseUnitOfWork` およびその内部のリポジトリをモック化します。

`tests/services/exercise/interfaces/api/v1/test_endpoints.py` ファイルでは、以下の方法でモック化を行っています。

1.  **`override_get_session` フィクスチャ**: FastAPI の依存性注入 (`Depends(get_session)`) をオーバーライドし、モックのデータベースセッション (`AsyncMock`) を提供します。これにより、API エンドポイント関数が呼び出されたときに、実際のデータベースセッションではなくモックセッションが渡されるようになります。
2.  **`mock_uow` フィクスチャ**: `mocker.patch` を使用して `ExerciseUnitOfWork` クラス自体をモック化します。そして、モック化された UoW インスタンスの `exercises` 属性を `AsyncMock` に設定し、リポジトリメソッド (`find_by_name`, `add`, `find_all`, `find_by_id`) の戻り値やサイドエフェクトを制御します。

```python
# tests/services/exercise/interfaces/api/v1/test_endpoints.py から抜粋

# データベースセッションの依存関係をオーバーライドするための関数
@pytest.fixture(scope="function")
def override_get_session():
    """データベースセッションの依存関係をオーバーライドするフィクスチャ"""
    mock_session = AsyncMock()
    # UnitOfWorkがセッションを取得する際にこのモックセッションを返すように設定
    mock_session_factory = MagicMock()
    mock_session_factory.return_value = mock_session

    # get_session依存関係がこのモックセッションを返すように設定
    async def _override_get_session():
        yield mock_session

    # 依存関係をオーバーライド
    public_router.dependency_overrides[get_session] = _override_get_session

    yield mock_session, mock_session_factory

    # テスト後に依存関係のオーバーライドを解除
    public_router.dependency_overrides.clear()


# Unit of Workのモックを作成するフィクスチャ
@pytest.fixture(scope="function")
def mock_uow(mocker, override_get_session):
    """Unit of Workをモック化するフィクスチャ"""
    mock_session, mock_session_factory = override_get_session

    # ExerciseUnitOfWorkクラス自体をモック化
    mock_uow_class = mocker.patch(
        "src.services.exercise.interfaces.api.v1.endpoints.ExerciseUnitOfWork",
    )
    # モック化されたクラスのインスタンス（コンテキストマネージャ）をモック化
    mock_uow_instance = MagicMock()
    mock_uow_instance.__aenter__.return_value = mock_uow_instance  # async withに対応
    mock_uow_instance.__aexit__.return_value = None  # async withに対応

    # リポジトリのモックを作成
    mock_uow_instance.exercises = AsyncMock()

    # モック化されたExerciseUnitOfWorkクラスがインスタンス化されたときに、モックインスタンスを返すように設定
    mock_uow_class.return_value = mock_uow_instance

    # モックインスタンスを返す
    return mock_uow_instance
```

これらのフィクスチャを使用することで、各テスト関数内で `mock_uow` を引数として受け取り、データベース操作のモックを簡単に設定できます。

#### 非同期テスト (`pytest-asyncio`)

FastAPI のエンドポイントは非同期関数 (`async def`) であるため、テスト関数も非同期である必要があります。`pytest-asyncio` プラグインを使用すると、非同期テスト関数を `pytest` で実行できるようになります。

非同期テスト関数には `@pytest.mark.asyncio` デコレータを付けます。

```python
# tests/services/exercise/interfaces/api/v1/test_endpoints.py から抜粋

@pytest.mark.asyncio
async def test_create_exercise_success(mock_uow):
    """新しいエクササイズが正常に作成されるテスト"""
    # ... テストコード ...
    pass
```

#### テストの実行

プロジェクトルートディレクトリで以下のコマンドを実行すると、`tests/` ディレクトリ以下のすべてのテストが実行されます。

```bash
python -m pytest tests/
```

特定のテストファイルのみを実行したい場合は、ファイルパスを指定します。

```bash
python -m pytest tests/services/exercise/interfaces/api/v1/test_endpoints.py
```

このセクションが、`exercise` サービスのテストコードを理解し、自身のサービスにテストを実装する助けとなれば幸いです。

### 実装されているテストケースの解説

`tests/services/exercise/interfaces/api/v1/test_endpoints.py` ファイルには、`exercise` サービスの公開 API エンドポイント (`/exercises`) に対する以下のテストケースが実装されています。

#### `POST /exercises` (エクササイズ作成)

- `test_create_exercise_success`: 新しいエクササイズが正常に作成されることをテストします。リクエストボディで指定した名前、説明、期間が正しく保存され、レスポンスとして返されることを確認します。また、`ExerciseUnitOfWork` の `find_by_name` が `None` を返し、`add` と `commit` が適切に呼び出されることを検証します。
- `test_create_exercise_duplicate_name`: 同じ名前のエクササイズを作成しようとしたときに、400 Bad Request エラーが返されることをテストします。`ExerciseUnitOfWork` の `find_by_name` が既存のエクササイズを返し、`add` と `commit` が呼び出されないことを検証します。

#### `GET /exercises` (エクササイズ一覧取得)

- `test_get_exercises_success`: エクササイズの一覧が正常に取得されることをテストします。`ExerciseUnitOfWork` の `find_all` が返すモックのリストが、レスポンスとして正しくシリアライズされて返されることを確認します。
- `test_get_exercises_pagination`: `skip` および `limit` クエリパラメータを使用したページネーションが機能することをテストします。`ExerciseUnitOfWork` の `find_all` が、指定された `skip` と `limit` 引数で呼び出されることを検証します。

#### `GET /exercises/{exercise_id}` (特定エクササイズ取得)

- `test_get_exercise_by_id_success`: 指定された ID のエクササイズが正常に取得されることをテストします。`ExerciseUnitOfWork` の `find_by_id` が返すモックのエクササイズが、レスポンスとして正しくシリアライズされて返されることを確認します。
- `test_get_exercise_by_id_not_found`: 存在しない ID のエクササイズを取得しようとしたときに、404 Not Found エラーが返されることをテストします。`ExerciseUnitOfWork` の `find_by_id` が `None` を返し、404 エラーが適切に発生することを検証します。

### テストコードの構造と解説

`tests/services/exercise/interfaces/api/v1/test_endpoints.py` ファイルの主要な部分を以下に示し、その構造と各要素の役割を解説します。

```python
import uuid
from collections.abc import AsyncGenerator, Generator
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from src.services.exercise.infrastructure.database.db import get_session
from src.services.exercise.infrastructure.repositories.exercise_repository import Exercise

# F401: ExerciseUnitOfWork は mocker.patch で文字列として参照するため、直接インポートは不要
# from src.services.exercise.infrastructure.repositories.unit_of_work import ExerciseUnitOfWork
from src.services.exercise.interfaces.api.v1.endpoints import public_router

# TestClientを作成
client = TestClient(public_router)
HTTP_STATUS_OK = 200
HTTP_STATUS_BAD_REQUEST = 400
HTTP_STATUS_NOT_FOUND = 404 # 404ステータスコードを追加

# Exerciseエンティティのモックを作成するヘルパー関数
def create_mock_exercise(
    exercise_id: str | None = None,
    name: str = "Test Exercise",
    description: str | None = "A test description",
    duration: int = 30,
    created_at: datetime | None = None,
) -> Exercise:
    """Exerciseエンティティのモックを作成する"""
    if exercise_id is None:
        exercise_id = str(uuid.uuid4())
    if created_at is None:
        created_at = datetime.now(UTC)

    # MagicMockを使用して、属性アクセス可能なモックオブジェクトを作成
    mock_exercise = MagicMock(spec=Exercise)
    mock_exercise.id = exercise_id
    mock_exercise.name = name
    mock_exercise.description = description
    mock_exercise.duration = duration
    mock_exercise.created_at = created_at
    # Pydanticのfrom_ormメソッドが使用できるように__dict__属性を設定
    mock_exercise.__dict__ = {
        "id": exercise_id,
        "name": name,
        "description": description,
        "duration": duration,
        "created_at": created_at,
    }
    return mock_exercise


@pytest.fixture
def override_get_session() -> Generator[tuple[AsyncMock, MagicMock], None, None]:
    """データベースセッションの依存関係をオーバーライドするフィクスチャ"""
    mock_session = AsyncMock()
    # UnitOfWorkがセッションを取得する際にこのモックセッションを返すように設定
    mock_session_factory = MagicMock()
    mock_session_factory.return_value = mock_session

    # get_session依存関係がこのモックセッションを返すように設定
    async def _override_get_session() -> AsyncGenerator[AsyncMock, None]:
        yield mock_session

    # 依存関係をオーバーライド
    public_router.dependency_overrides[get_session] = _override_get_session

    yield mock_session, mock_session_factory

    # テスト後に依存関係のオーバーライドを解除
    public_router.dependency_overrides.clear()


# Unit of Workのモックを作成するフィクスチャ
@pytest.fixture
def mock_uow(mocker: MockerFixture, override_get_session: tuple[AsyncMock, MagicMock]) -> MagicMock:
    """モック化する Unit of Work フィクスチャ"""
    mock_session, mock_session_factory = override_get_session

    # ExerciseUnitOfWorkクラス自体をモック化
    mock_uow_class = mocker.patch(
        "src.services.exercise.interfaces.api.v1.endpoints.ExerciseUnitOfWork",
    )
    # モック化されたクラスのインスタンス(コンテキストマネージャ)をモック化
    mock_uow_instance = MagicMock()
    mock_uow_instance.__aenter__.return_value = mock_uow_instance  # async withに対応
    mock_uow_instance.__aexit__.return_value = None  # async withに対応

    # リポジトリのモックを作成
    mock_uow_instance.exercises = AsyncMock()

    # モック化されたExerciseUnitOfWorkクラスがインスタンス化されたときに、モックインスタンスを返すように設定
    mock_uow_class.return_value = mock_uow_instance

    # モックインスタンスを返す
    return mock_uow_instance


# POST /exercises のテスト
@pytest.mark.asyncio
async def test_create_exercise_success(mock_uow: MagicMock) -> None:
    """新しいエクササイズが正常に作成されることをテストする"""
    exercise_data = {"name": "Push-ups", "description": "Standard push-ups", "duration": 15}

    # find_by_nameがNoneを返すように設定(重複なし)
    mock_uow.exercises.find_by_name.return_value = None

    # Exerciseエンティティのaddメソッドが呼び出されたときに、引数として渡されたエンティティを保持するように設定
    added_exercise = None

    async def mock_add(exercise: Exercise) -> None:
        nonlocal added_exercise
        added_exercise = exercise

    mock_uow.exercises.add.side_effect = mock_add

    response = client.post("/exercises", json=exercise_data)
    assert response.status_code == HTTP_STATUS_OK # ステータスコードの検証をassertに変更
    response_json = response.json()
    assert response_json["name"] == exercise_data["name"] # 検証をassertに変更
    assert response_json["description"] == exercise_data["description"] # 検証をassertに変更
    assert response_json["duration"] == exercise_data["duration"] # 検証をassertに変更
    assert "id" in response_json # 検証をassertに変更
    assert "created_at" in response_json # 検証をassertに変更

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_name.assert_called_once_with(exercise_data["name"])
    mock_uow.exercises.add.assert_called_once()
    mock_uow.commit.assert_called_once()

    # addメソッドに渡されたエンティティが正しいか確認
    assert added_exercise is not None # 検証をassertに変更
    assert added_exercise.name == exercise_data["name"] # 検証をassertに変更
    assert added_exercise.description == exercise_data["description"] # 検証をassertに変更
    assert added_exercise.duration == exercise_data["duration"] # 検証をassertに変更


@pytest.mark.asyncio
async def test_create_exercise_duplicate_name(mock_uow: MagicMock) -> None:
    """同じ名前のエクササイズ作成時に400エラーが返されることをテストする"""
    exercise_data = {"name": "Push-ups", "description": "Standard push-ups", "duration": 15}

    # find_by_nameが既存のエクササイズを返すように設定(重複あり)
    mock_uow.exercises.find_by_name.return_value = create_mock_exercise(name=exercise_data["name"])

    response = client.post("/exercises", json=exercise_data)
    assert response.status_code == HTTP_STATUS_BAD_REQUEST # 検証をassertに変更
    assert response.json() == {"detail": "Exercise with this name already exists"} # 検証をassertに変更

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_name.assert_called_once_with(exercise_data["name"])
    mock_uow.exercises.add.assert_not_called()
    mock_uow.commit.assert_not_called()


# GET /exercises のテスト
@pytest.mark.asyncio
async def test_get_exercises_success(mock_uow: MagicMock) -> None:
    """エクササイズ一覧が正常に取得されることをテストする"""
    mock_exercises = [
        create_mock_exercise(name="Exercise 1", duration=10),
        create_mock_exercise(name="Exercise 2", duration=20),
    ]

    # find_allがモックのエクササイズリストを返すように設定
    mock_uow.exercises.find_all.return_value = mock_exercises

    response = client.get("/exercises")

    assert response.status_code == HTTP_STATUS_OK # 検証をassertに変更
    response_json = response.json()
    assert len(response_json) == 2
    assert response_json[0]["name"] == "Exercise 1"
    assert response_json[1]["name"] == "Exercise 2"

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_all.assert_called_once_with(skip=0, limit=10)


@pytest.mark.asyncio
async def test_get_exercises_pagination(mock_uow: MagicMock) -> None:
    """エクササイズ一覧取得時のページネーションが機能することをテストする"""
    mock_exercises = [
        create_mock_exercise(name="Exercise 3", duration=30),
    ]

    # find_allがモックのエクササイズリストを返すように設定
    mock_uow.exercises.find_all.return_value = mock_exercises

    response = client.get("/exercises?skip=10&limit=1")

    assert response.status_code == HTTP_STATUS_OK # 検証をassertに変更
    response_json = response.json()
    assert len(response_json) == 1
    assert response_json[0]["name"] == "Exercise 3"

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_all.assert_called_once_with(skip=1=10, limit=1) # 修正: skip=1=10 -> skip=10


# GET /exercises/{exercise_id} のテスト
@pytest.mark.asyncio
async def test_get_exercise_by_id_success(mock_uow: MagicMock) -> None:
    """指定されたIDのエクササイズが正常に取得されることをテストする"""
    exercise_id = str(uuid.uuid4())
    mock_exercise = create_mock_exercise(exercise_id=exercise_id, name="Specific Exercise")

    # find_by_idがモックのエクササイズを返すように設定
    mock_uow.exercises.find_by_id.return_value = mock_exercise

    response = client.get(f"/exercises/{exercise_id}")

    assert response.status_code == HTTP_STATUS_OK # 検証をassertに変更
    response_json = response.json()
    assert response_json["id"] == exercise_id
    assert response_json["name"] == "Specific Exercise"

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_id.assert_called_once_with(exercise_id)


@pytest.mark.asyncio
async def test_get_exercise_by_id_not_found(mock_uow: MagicMock) -> None:
    """存在しないIDのエクササイズ取得時に404エラーが返されることをテストする"""
    exercise_id = str(uuid.uuid4())

    # find_by_idがNoneを返すように設定(見つからない)
    mock_uow.exercises.find_by_id.return_value = None

    response = client.get(f"/exercises/{exercise_id}")

    assert response.status_code == HTTP_STATUS_NOT_FOUND # 検証をassertに変更
    assert response.json() == {"detail": "Exercise not found"} # 検証をassertに変更

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_id.assert_called_once_with(exercise_id)
```

このチュートリアルが、Biblio フレームワークでのマイクロサービス開発の第一歩となることを願っています。
