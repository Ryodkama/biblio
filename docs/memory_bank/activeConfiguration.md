# Active Configuration

## article_collector サービス設定

`src/services/article_collector/config/service.yaml` に基づく現在の設定パラメータは以下の通りです。

```yaml
name: article_collector
public_enabled: true
internal_enabled: true
timeout: 60
log_level: info
dependencies: []

settings:
  description: 記事収集と管理のためのサービス
  version: 1.0.0

  # 記事取得先URLリスト
  rss_config:
    name: "RSS Feeds"
    days_threshold: 1
    rss_urls:
      - category: "AI"
        url: "https://zenn.dev/topics/ai/feed"
      - category: "AI"
        url: "https://zenn.dev/topics/機械学習/feed"
      - category: "AI"
        url: "https://zenn.dev/topics/npl/feed"
      - category: "AI"
        url: "https://zenn.dev/topics/llm/feed"
      - category: "AI"
        url: "https://qiita.com/tags/ai/feed.atom"
      - category: "AI"
        url: "https://huggingface.co/blog/feed.xml"
      - category: "AI"
        url: "https://rss.arxiv.org/rss/cs.AI"
      - category: "AI"
        url: "https://deepmind.com/blog/feed/basic/"
      - category: "AI"
        url: "https://openai.com/blog/rss.xml"
      - category: "AI"
        url: "https://feeds.feedburner.com/blogspot/gJZg"
      - category: "AI"
        url: "https://pytorch.org/feed.xml"
      - category: "AI"
        url: "https://www.ai-shift.co.jp/techblog/feed"
      - category: "AI"
        url: "https://aws.amazon.com/jp/blogs/machine-learning/feed/"
      - category: "AI"
        url: "https://research.google/blog/rss/"
      - category: "AI"
        url: "https://rss.itmedia.co.jp/rss/2.0/aiplus.xml"

  database:
    host: localhost
    port: 3306
    user: root
    password: rootpassword # 注意: 本番環境では秘匿情報として管理すべき
    database: article_collector
    pool_size: 5
    max_overflow: 10
    pool_timeout: 30
    pool_recycle: 1800

  # キャッシュ設定
  cache_enabled: true
  cache_ttl: 1800

  # ページネーション設定
  default_page_size: 100
  max_page_size: 100

  # 記事処理設定
  auto_categorize: true
  extract_keywords: true
  summarize: false

  # 外部API連携設定
  notify_on_new: false
  notification_endpoint: null
```

## 環境変数と設定

設定の一部は環境変数によってオーバーライドされる可能性がありますが、コードベースからは具体的な環境変数マッピングは明確ではありません。一般的に、データベース接続情報や外部サービスのエンドポイント/認証情報などは環境変数から供給されるべきです。

## 構成オプション

`service.yaml` には、RSS フィードの URL リスト、データベース接続設定、キャッシュ設定、ページネーション設定、記事処理オプション（自動カテゴリ分類、キーワード抽出、要約）、外部 API 連携設定など、様々な構成オプションが含まれています。これらの設定により、サービスの振る舞いを調整できます。
