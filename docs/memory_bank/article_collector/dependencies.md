# article_collector Service Dependencies

## 他のサービスへの依存関係

コードベースの分析に基づくと、`article_collector` サービスは現時点で他のマイクロサービスへの明示的なコードレベルでの依存関係を持っていません。ただし、内部 API (`/internal/sync`, `/internal/status`) は、システム内の他のサービスによって呼び出されることを想定している可能性があります。

## 外部 API との統合

`article_collector` サービスは、以下の外部 API と統合または潜在的に統合します。

- **RSS フィード**: 記事収集の主要なソースとして、外部の RSS フィード URL からデータを取得します。これは `rss_fetcher.py` で実装されています。
- **Gemini API (潜在的)**: `src/common/connectors/gemini` および `src/services/article_collector/infrastructure/external_services/gemini` ディレクトリの存在は、Google Gemini API との連携機能が実装されている、または将来的に実装される可能性を示唆しています。これは、記事コンテンツの解析（要約、キーワード抽出、カテゴリ分類など）に使用されると考えられます。

## データベースとの関係

`article_collector` サービスは、MySQL データベースに強く依存しています。

- **データ永続化**: 収集した記事、記事ソース、およびタグ情報は MySQL データベースに保存されます。
- **リポジトリ**: データベースとのすべてのやり取りは、`ArticleRepository`, `ArticleSourceRepository`, `TagRepository` を介して行われ、データ永続化ロジックが抽象化されています。
- **マイグレーション**: データベーススキーマの変更は、Alembic を使用したマイグレーションによって管理されます。
