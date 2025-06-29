# article_collector Service API

## Public API (`/articles`, `/article/{article_id}`, `/fetch-rss-sync`, `/fetch-rss`)

`article_collector` サービスの公開 API は、外部クライアントや他のサービスが記事データの取得や RSS 収集のトリガーに使用します。

### `GET /articles`

- **説明**: 保存されている記事の一覧を取得します。
- **メソッド**: `GET`
- **パス**: `/articles`
- **パラメータ**: なし
- **レスポンス**: 記事オブジェクトのリスト。各記事オブジェクトには、ID, タイトル, URL, 公開日, ソース情報, サマリー, コンテンツプレビュー, 作成日が含まれます。
- **例**:
  ```bash
  GET /articles
  ```
  ```json
  [
    {
      "id": "...",
      "title": "...",
      "url": "...",
      "published_at": "...",
      "source": {
        "id": "...",
        "name": "...",
        "url": "..."
      },
      "summary": "...",
      "content_preview": "...",
      "created_at": "..."
    },
    ...
  ]
  ```

### `GET /article/{article_id}`

- **説明**: 指定された ID の特定の記事を取得します。
- **メソッド**: `GET`
- **パス**: `/article/{article_id}`
- **パスパラメータ**:
  - `article_id` (integer): 取得したい記事の ID。
- **レスポンス**: 指定された記事オブジェクト。記事が見つからない場合は 404 エラー。
- **例**:
  ```bash
  GET /article/123
  ```
  ```json
  {
    "id": "123",
    "title": "...",
    "url": "...",
    "published_at": "...",
    "source": {
      "id": "...",
      "name": "...",
      "url": "..."
    },
    "summary": "...",
    "content_preview": "...",
    "created_at": "..."
  }
  ```

### `POST /fetch-rss-sync`

- **説明**: 指定された RSS 設定で記事を同期的に取得します。取得した記事はデータベースには保存されず、レスポンスとして直接返されます。
- **メソッド**: `POST`
- **パス**: `/fetch-rss-sync`
- **リクエストボディ**:
  ```json
  {
    "name": "string",
    "days_threshold": 0,
    "rss_urls": [
      {
        "category": "string",
        "url": "string"
      }
    ]
  }
  ```
- **レスポンス**: 取得結果を含むオブジェクト。
  ```json
  {
    "notifier_name": "string",
    "processed_feeds": {
      "string": "SUCCESS"
    },
    "total_new_articles": 0,
    "articles": [
      {
        "title": "string",
        "url": "string",
        "pubtime": "2024-01-01T00:00:00Z",
        "content": "string",
        "category": "string"
      }
    ]
  }
  ```
- **エラー処理**: RSS 取得中にエラーが発生した場合は 500 エラー。

### `POST /fetch-rss`

- **説明**: 指定された RSS 設定で記事を非同期的に取得し、データベースに保存します。保存処理はバックグラウンドタスクとして実行されます。
- **メソッド**: `POST`
- **パス**: `/fetch-rss`
- **リクエストボディ**:
  ```json
  {
    "name": "string",
    "days_threshold": 0,
    "rss_urls": [
      {
        "category": "string",
        "url": "string"
      }
    ]
  }
  ```
- **レスポンス**: 保存処理がバックグラウンドタスクとして追加されたことを示すメッセージ。
  ```json
  {
    "message": "バックグラウンドタスクとして記事保存を追加しました"
  }
  ```
- **エラー処理**: RSS 取得または保存中にエラーが発生した場合は 500 エラー。

## Internal API (`/internal/sync`, `/internal/status`)

`article_collector` サービスの内部 API は、システム内部での記事同期のトリガーや状態確認に使用されます。

### `POST /internal/sync`

- **説明**: 記事の同期処理をトリガーします。具体的な同期ロジックはコードベースからは不明ですが、おそらく設定された RSS フィードからの定期的な収集などを開始します。
- **メソッド**: `POST`
- **パス**: `/internal/sync`
- **パラメータ**: なし
- **レスポンス**: 同期処理が開始されたことを示すステータス。
  ```json
  {
    "status": "success"
  }
  ```

### `GET /internal/status`

- **説明**: 記事同期の現在の状態を取得します。
- **メソッド**: `GET`
- **パス**: `/internal/status`
- **パラメータ**: なし
- **レスポンス**: 同期状態を示す情報。現時点では最終同期時刻のみが含まれています。
  ```json
  {
    "last_sync": "2025-03-20T00:00:00" # 例
  }
  ```
