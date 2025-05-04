# article_collector Service Implementation

## コア機能の実装詳細

`article_collector` サービスのコア機能は、主に以下のコンポーネントによって実装されています。

- **RSSFetcher (`application/v1/services/rss_fetcher.py`)**:
  - 指定された RSS フィード URL から記事を取得し、パースします。
  - 記事の公開日を基に、指定された日数閾値内の記事のみをフィルタリングします。
  - 取得した記事データを `RSSArticle` エンティティとして返します。
- **ArticleService (`application/v1/services/article_service.py`)**:
  - `RSSArticle` オブジェクトをドメインモデルの `Article` に変換します。
  - 記事ソースの取得または新規作成を管理します。
  - 記事にタグ（カテゴリ）を関連付けます。
  - データベースリポジトリ (`ArticleRepository`, `ArticleSourceRepository`, `TagRepository`) を使用して、記事、ソース、タグを永続化します。
  - 記事の URL に基づいて重複をチェックし、既存の記事はスキップします。
  - 記事コンテンツから簡易的なサマリーを生成します。
- **Repositories (`infrastructure/repositories`)**:
  - `ArticleRepository`, `ArticleSourceRepository`, `TagRepository` が、それぞれのドメインエンティティとデータベースモデル間のマッピングおよび CRUD 操作を抽象化します。
  - SQLAlchemy ORM を使用してデータベースと通信します。
- **API Endpoints (`interfaces/api/v1`)**:
  - FastAPI ルーターを使用して、公開 API (`articles.py`) および内部 API (`internal/article.py`, `internal/sync.py`) のエンドポイントを定義します。
  - リクエストのバリデーションとレスポンスのシリアライゼーションに Pydantic モデルを使用します。
  - データベースセッションの管理に依存性注入 (`Depends(get_session)`) を使用します。
  - 非同期処理 (`BackgroundTasks`) を使用して、時間のかかる記事保存処理をバックグラウンドで実行します。

## 重要なコードパターン

- **ドメインモデルとインフラストラクチャの分離**: ドメインエンティティ (`domain/entities`) は永続化の詳細から分離されており、リポジトリ (`infrastructure/repositories`) がその仲介を行います。
- **非同期 I/O**: データベース操作や外部 API 呼び出しには非同期処理 (`async/await`) が使用されており、サービスの応答性を向上させています。
- **設定管理**: `service.yaml` ファイルを使用してサービス固有の設定を管理し、コードから分離しています。

## アルゴリズムの解説

- **RSS フィード取得**: `RSSFetcher` は、設定された各 RSS フィード URL に対して HTTP リクエストを行い、レスポンスをパースして記事データを抽出します。記事の公開日をチェックし、指定された日数閾値より新しい記事のみを処理対象とします。
- **記事保存ロジック**: `ArticleService.save_rss_articles` メソッドは、取得した RSS 記事リストをイテレートします。各記事について、まずその URL がデータベースに既に存在するかを確認します。存在しない場合、RSS 記事データをドメインの `Article` エンティティに変換し、関連するソースとタグを取得または作成し、記事をデータベースに保存します。
- **簡易サマリー生成**: `_generate_summary` メソッドは、記事コンテンツの先頭から指定された最大長までの文字列を抽出し、最後の単語が途切れないように調整してサマリーとします。これは非常に基本的な実装であり、より高度な要約アルゴリズムに置き換えることが可能です。
