# Tech Infrastructure

## 使用技術スタックの詳細リスト

コードベースおよびディレクトリ構造から検出された主要な技術スタックは以下の通りです。

- **言語**: Python
- **フレームワーク**:
  - FastAPI: API エンドポイントの実装に使用されています。
  - SQLAlchemy: データベース操作（ORM）に使用されています。
  - Alembic: データベースマイグレーションに使用されています。
- **データベース**: MySQL (docker-compose.yaml およびデータベース接続設定から推測)
- **パッケージ管理**: Poetry (pyproject.toml から推測)
- **コンテナ**: Docker (docker-compose.yaml および Dockerfile から推測)
- **その他ライブラリ**:
  - `feedparser`: RSS フィードのパースに使用されている可能性があります（`rss_fetcher.py` の機能より推測）。
  - `pydantic`: データモデルの定義とバリデーションに使用されています。

## インフラストラクチャ構成

現在のコードベースからは、詳細な本番インフラストラクチャ構成は明確ではありませんが、開発/テスト環境の構成が `docker-compose.yaml` から推測できます。

- **コンテナ化**: 各サービス（現時点では `article_collector` および `exercise`）は Docker コンテナとして実行されるように構成されています。
- **データベース**: 独立した MySQL コンテナとして実行されます。
- **ネットワーク**: Docker ネットワークを使用してサービス間およびサービスとデータベース間の通信が行われます。

本番環境では、Kubernetes や ECS などのコンテナオーケストレーションプラットフォーム、マネージドデータベースサービスなどが使用される可能性があります。

## 外部依存関係

`article_collector` サービスは、以下の外部依存関係を持っています。

- **RSS フィード**: 記事収集のために外部の RSS フィード URL にアクセスします。
- **MySQL データベース**: 記事データ永続化のために外部の MySQL インスタンスに依存します。
- **Gemini API (示唆)**: `src/common/connectors/gemini` および `src/services/article_collector/infrastructure/external_services/gemini` ディレクトリの存在は、Google Gemini API との連携機能が実装されている、または将来的に実装される可能性を示唆しています。これは、記事コンテンツの解析（要約、キーワード抽出、カテゴリ分類など）に使用される可能性があります。

`exercise` サービスは、MySQL データベースに依存していることがファイル構造から推測されます。
