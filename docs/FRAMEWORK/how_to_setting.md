# Biblio フレームワークの設定管理ガイド

このドキュメントでは、Biblio マイクロサービスフレームワークにおける設定管理の仕組みと、新しいサービスを作成する際の設定値の登録方法について説明します。

## 目次

1. [設定管理の概要](#設定管理の概要)
2. [設定の階層構造](#設定の階層構造)
3. [設定クラスの実装](#設定クラスの実装)
4. [設定値の読み込みと検証](#設定値の読み込みと検証)
5. [新しいサービスの設定登録手順](#新しいサービスの設定登録手順)
6. [設定値の優先順位](#設定値の優先順位)
7. [実装例](#実装例)
8. [トラブルシューティング](#トラブルシューティング)

## 設定管理の概要

Biblio フレームワークでは、`ConfigBase`クラスを基盤とした型安全な設定管理システムを採用しています。このシステムには以下の特徴があります：

- Pydantic を使用した型検証
- 複数のソース（YAML、環境変数、コマンドライン引数）からの設定読み込み
- 階層的な設定構造
- デフォルト値の提供
- カスタム検証ロジック

## 設定の階層構造

Biblio フレームワークの設定は以下の階層構造になっています：

1. **サーバー全体の設定** (`ServerConfig`) - 全サービス共通の設定
2. **サービス固有の設定** (`ServiceConfig`) - 各サービスの基本設定
3. **サービス詳細設定** (各サービスの独自設定クラス) - サービス固有の詳細設定

## 設定クラスの実装

### ConfigBase クラス

すべての設定クラスは `ConfigBase` 抽象基底クラスを継承します。このクラスは以下のメソッドを提供しています：

- `get_default()` - デフォルト設定値を返す
- `validate()` - 設定値の検証を行う
- `from_yaml()` - YAML ファイルから設定を読み込む
- `from_env()` - 環境変数から設定を読み込む
- `from_args()` - コマンドライン引数から設定を読み込む
- `load()` - 優先順位に従って設定をロードする
- `_merge_configs()` - 複数の設定をマージする

### サービス設定の実装方法

各サービスは以下の 2 つの設定クラスを実装する必要があります：

1. **設定モデルクラス** (Pydantic モデル)：サービス固有の設定項目を定義
2. **設定管理クラス** (`ConfigBase`の継承クラス)：設定の読み込みと検証ロジックを提供

## 設定値の読み込みと検証

### 設定ソース

Biblio フレームワークは以下のソースから設定を読み込むことができます：

1. **YAML ファイル** - `config/service.yaml` などの設定ファイル
2. **環境変数** - 特定のプレフィックスを持つ環境変数
3. **コマンドライン引数** - 起動時に指定される引数

### 設定の検証

設定値は `validate()` メソッドで検証されます。このメソッドは `(bool, list[str])` のタプルを返し、最初の要素は検証結果、2 番目の要素はエラーメッセージのリストです。

## 新しいサービスの設定登録手順

新しいサービスを作成する際の設定登録手順は以下の通りです：

### 1. 設定モデルクラスの定義

まず、サービス固有の設定項目を定義する Pydantic モデルを作成します：

```python
from pydantic import BaseModel, Field
from modules.framework.mysql.database import DatabaseConfig

class MyServiceSettings(BaseModel):
    """サービス固有の設定モデル"""

    # データベース設定
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    # サービス固有の設定
    feature_enabled: bool = True
    cache_ttl: int = 3600
    max_items: int = 100
    api_key: str | None = None
```

### 2. 設定管理クラスの実装

次に、`ConfigBase`を継承した設定管理クラスを実装します：

```python
from modules.framework.src.config.base import ConfigBase

class MyServiceConfig(ConfigBase[MyServiceSettings]):
    """設定管理クラス"""

    @classmethod
    def get_default(cls) -> MyServiceSettings:
        """デフォルト設定を取得する"""
        return MyServiceSettings(
            database=DatabaseConfig(
                host="localhost",
                port=3306,
                user="root",
                password="",
                database="my_service_db",
            ),
            feature_enabled=True,
            cache_ttl=3600,
            max_items=100,
        )

    @classmethod
    def validate(cls, config: MyServiceSettings) -> tuple[bool, list[str]]:
        """設定値の検証を行う"""
        errors = []

        # 設定値の検証ロジック
        if config.cache_ttl <= 0:
            errors.append("cache_ttl must be greater than 0")

        if config.max_items <= 0 or config.max_items > 1000:
            errors.append("max_items must be between 1 and 1000")

        return len(errors) == 0, errors

    @classmethod
    def get_model_class(cls) -> type[MyServiceSettings]:
        """設定モデルクラスを取得する"""
        return MyServiceSettings
```

### 3. YAML ファイルの作成

サービスディレクトリに `config/service.yaml` ファイルを作成します：

```yaml
name: my_service
public_enabled: true
internal_enabled: true
timeout: 60
log_level: info
dependencies: []

settings:
  # データベースを使用する場合
  database:
    host: localhost
    port: 3306
    user: root
    password: rootpassword
    database: my_service_db
    pool_size: 5

  # サービス固有の設定
  feature_enabled: true
  cache_ttl: 3600
  max_items: 100
  api_key: null
```

### 4. サービスクラスでの設定登録

最後に、`BibService`を継承したサービスクラスで設定クラスを登録します：

```python
from modules.framework.src.service_registry.registry import register_service
from modules.framework.src.service_registry.service import BibService

@register_service
class MyService(BibService[MyServiceSettings]):
    """新しいサービスの実装"""

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービスの初期化処理"""
        # 設定クラスを登録
        cls.register_config_class(MyServiceConfig)

        # 公開ルーターを登録
        cls.register_public_routers([
            "src.services.my_service.interfaces.api.v1.endpoints:public_router",
        ])

        # 内部ルーターを登録
        cls.register_internal_routers([
            "src.services.my_service.interfaces.api.v1.internal.internal_endpoints:router",
        ])

        # 設定情報をログに出力
        service_config = cls.get_service_config()
        logger.info("Service config loaded: %s", service_config)
```

## 設定値の優先順位

設定値の読み込み時には、以下の優先順位が適用されます（上に行くほど優先度が高い）：

1. コマンドライン引数
2. 環境変数
3. YAML ファイル
4. デフォルト値

例えば、YAML ファイルで `cache_ttl: 3600` と設定されていても、環境変数 `MY_SERVICE_CACHE_TTL=7200` が設定されていれば、環境変数の値が優先されます。

## 実装例

### 実際のサービス実装例（ArticleCollectorService）

`article_collector` サービスの設定実装を見てみましょう：

#### 1. 設定モデル（ArticleServiceConfig）

```python
class ArticleSourceConfig(BaseModel):
    """記事ソースの設定"""
    name: str
    url: HttpUrl
    api_key: str | None = None
    enabled: bool = True
    fetch_interval: int = 3600  # デフォルトは1時間ごと
    timeout: int = 30  # 秒
    retry_count: int = 3

class ArticleServiceConfig(BaseModel):
    """記事収集サービスの設定"""
    # 記事取得先URLリスト
    sources: list[ArticleSourceConfig] = Field(default_factory=list)

    # 記事キャッシュ設定
    cache_enabled: bool = True
    cache_ttl: int = 1800  # 秒

    # ページネーション設定
    default_page_size: int = 20
    max_page_size: int = 100

    # 記事処理設定
    auto_categorize: bool = True
    extract_keywords: bool = True
    summarize: bool = False

    # 外部API連携設定
    notify_on_new: bool = False
    notification_endpoint: HttpUrl | None = None

    api_key: str | None = None

    # データベース設定
    database: DatabaseConfig = Field(
        default_factory=lambda: DatabaseConfig(
            host="localhost",
            port=3306,
            user="",
            password="",
            database="",
            pool_size=5,
        ),
    )
```

#### 2. 設定管理クラス（ArticleCollectorConfig）

```python
class ArticleCollectorConfig(ConfigBase[ArticleServiceConfig]):
    """記事収集サービスの設定管理クラス"""

    @classmethod
    def get_default(cls) -> ArticleServiceConfig:
        """デフォルト設定を取得する"""
        # デフォルトの記事ソース
        default_sources = [
            ArticleSourceConfig(
                name="Tech News",
                url="https://example.com/tech-news",
                enabled=True,
                fetch_interval=1800,  # 30分ごと
            ),
            # 他のデフォルトソース...
        ]

        return ArticleServiceConfig(
            sources=default_sources,
            cache_enabled=True,
            cache_ttl=1800,
            # その他のデフォルト設定...
        )

    @classmethod
    def validate(cls, config: ArticleServiceConfig) -> tuple[bool, list[str]]:
        """設定値を検証する"""
        errors = []

        # ソース設定の検証
        for _, source in enumerate(config.sources):
            if source.enabled:
                if source.fetch_interval <= 0:
                    errors.append(f"Source {source.name}: fetch_interval must be greater than 0")
                # 他の検証...

        # 通知設定の検証
        if config.notify_on_new and not config.notification_endpoint:
            errors.append("notification_endpoint must be set when notify_on_new is enabled")

        return len(errors) == 0, errors
```

#### 3. サービスクラスでの登録（ArticleCollectorService）

```python
@register_service
class ArticleCollectorService(BibService[ArticleServiceConfig]):
    """記事収集サービス"""

    @classmethod
    def initialize_service(cls, settings: dict | None = None) -> None:
        """サービスの初期化処理"""
        logger.info("Initializing ArticleCollectorService with settings: %s", settings)

        # 設定クラスを登録
        cls.register_config_class(ArticleCollectorConfig)

        # 公開ルーターを登録
        cls.register_public_routers([
            "src.services.article_collector.interfaces.api.v1.articles:public_router",
        ])

        # 内部ルーターを登録
        cls.register_internal_routers([
            "src.services.article_collector.interfaces.api.v1.internal.sync:router",
        ])

        # 設定情報をログに出力
        service_config = cls.get_service_config()
        logger.debug("Service config: %s", service_config)

        # データベース初期化
        cls._db_init_task = asyncio.create_task(startup_db_client(service_config.database))

        logger.info("ArticleCollectorService initialized successfully")
```

## トラブルシューティング

### よくある問題と解決方法

1. **設定が読み込まれない**

   - YAML ファイルのパスが正しいか確認する
   - 設定クラスが正しく登録されているか確認する
   - ログレベルを DEBUG にして詳細を確認する

2. **環境変数が反映されない**

   - 環境変数のプレフィックスが正しいか確認する
   - ネストされたフィールドの場合、区切り文字が `__` (アンダースコア 2 つ) になっているか確認する

3. **デフォルト値が使われてしまう**
   - 設定ファイルが見つからない場合、デフォルト値が使用される
   - ログを確認して設定ファイルの読み込みエラーがないかチェックする

### ログの活用

設定の読み込みプロセスを追跡するために、ログレベルを DEBUG に設定すると詳細な情報が得られます：

```bash
python -m modules.framework.src.cmd server start --log-level debug
```

---

この設定管理システムを活用することで、環境ごとに異なる設定を柔軟に管理し、型安全な方法でサービスに提供することができます。新しいサービスを作成する際は、このガイドに従って設定クラスを実装し、必要な設定値を適切に定義してください。
