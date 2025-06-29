# Service Map

## システムサービスマップ

現時点で識別されているマイクロサービスは `article_collector` のみです。

```mermaid
graph TD
    article_collector --> MySQL[Database: MySQL]
    article_collector --> ExternalRSS[External: RSS Feeds]
    article_collector --> ExternalGemini[External: Gemini API (Potential)]
```

### article_collector

- **説明**: 記事の収集、保存、管理、および提供を行うサービス。
- **API エンドポイント**:
  - Public:
    - `GET /articles`: 記事一覧を取得
    - `GET /article/{article_id}`: 特定の記事を取得
    - `POST /fetch-rss-sync`: RSS を同期的に取得 (保存なし)
    - `POST /fetch-rss`: RSS を非同期的に取得 (保存あり)
  - Internal:
    - `POST /internal/sync`: 記事同期をトリガー
    - `GET /internal/status`: 同期状態を取得
- **依存関係**:
  - MySQL データベース
  - 外部 RSS フィード
  - Gemini API (コードベースの痕跡から推測される潜在的な依存関係)
- **バージョン**: 1.0.0 (service.yaml より)
