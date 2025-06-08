# フレームワーク Redis Pub/Sub 機能 設計書

## 1. はじめに

この設計書は、本プロジェクトのフレームワーク (`modules/framework`) に Redis Pub/Sub 機能を追加するための設計について記述します。マイクロサービス間の非同期メッセージングを共通基盤として提供することで、サービス間の疎結合性を高め、リアルタイムなイベント通知やデータ連携を効率的に実現することを目的とします。

## 2. 技術スタック

- **メッセージングミドルウェア**: Redis
- **Redis クライアントライブラリ**: `aioredis` (Python の非同期 I/O に対応)
- **言語**: Python

## 3. アーキテクチャ設計

フレームワーク内の Redis Pub/Sub モジュールは、以下の主要コンポーネントで構成されます。

```mermaid
componentDiagram
    [Service A] --> [Framework Redis Pub/Sub] : Publish
    [Service B] --> [Framework Redis Pub/Sub] : Subscribe
    [Framework Redis Pub/Sub] --> [Redis Server] : PUBLISH/SUBSCRIBE
    [Redis Server] --> [Framework Redis Pub/Sub] : Message Delivery
```

- **Redis Connection Manager**: Redis サーバーへの接続確立、管理、接続プールの維持、自動再接続を担当します。
- **Publisher**: メッセージを指定されたチャネルに送信する機能を提供します。メッセージのシリアライズを行います。
- **Subscriber**: 特定のチャネルを購読し、受信したメッセージを登録されたハンドラーに渡します。メッセージのデシリアライズを行います。
- **Event Handlers**: サービス側で実装される、メッセージ受信時に実行される非同期関数です。

サービスは、フレームワークが提供する Publisher および Subscriber インターフェースを通じて Redis Pub/Sub 機能を利用します。

## 4. ディレクトリ設計

`modules/framework` ディレクトリ内に、Redis Pub/Sub 関連のコードを配置するための新しいディレクトリを作成します。

```
modules/framework/
└── redis_pubsub/
    ├── __init__.py
    ├── connection_manager.py  # Redis接続管理
    ├── publisher.py           # メッセージ送信機能
    ├── subscriber.py          # メッセージ購読機能とハンドラー管理
    ├── exceptions.py          # 関連例外定義
    └── types.py               # 型ヒント定義 (メッセージペイロードなど)
```

## 5. 主要な機能と仕組み

- **接続管理**:
  - アプリケーション起動時に設定に基づき Redis への非同期接続を確立します。
  - 接続プールを使用して、複数の Publish/Subscribe 操作に対応します。
  - 接続断を検知し、自動的に再接続を試みます。
- **Publish 機能**:
  - `publish(channel: str, message: Dict)` のようなインターフェースを提供します。
  - 入力された Python 辞書 (`message`) を JSON 文字列にシリアライズして Redis に送信します。
  - 送信エラー発生時のロギングや、必要に応じたリトライ機構を検討します。
- **Subscribe 機能**:
  - `subscribe(channel: str, handler: Callable[[Dict], Awaitable[None]])` のようなインターフェースを提供します。
  - 指定されたチャネルを購読し、メッセージ受信用の非同期ループを開始します。
  - 受信したメッセージペイロード（バイト列）を JSON としてデシリアライズし、Python 辞書に変換します。
  - デシリアライズされたメッセージを、登録されたハンドラー関数に渡して実行します。
  - ハンドラー実行中のエラーを捕捉し、適切にロギングします。
- **メッセージ形式**:
  - メッセージペイロードの標準形式として JSON を採用します。これにより、異なるサービス間でのデータ交換が容易になります。
  - メッセージには、イベントタイプ、データ本体、タイムスタンプなどのメタデータを含めることを推奨します。
- **エラーハンドリング**:
  - Redis 接続エラー、Publish エラー、Subscribe エラー、メッセージ処理エラーなど、発生しうるエラーを適切に捕捉し、ロギングします。
  - 重要なエラーについては、監視システムへの通知を検討します。

## 6. シーケンス図

### メッセージ Publish シーケンス

```mermaid
sequenceDiagram
    participant Service as サービス
    participant Framework as Framework Redis Pub/Sub
    participant Redis as Redis Server

    Service->>Framework: publish("channel_name", {"data": "..."})
    Framework->>Framework: メッセージをシリアライズ
    Framework->>Redis: PUBLISH channel_name message_payload
    Redis-->>Framework: 応答 (成功/失敗)
    Framework->>Service: 処理完了 (非同期)
```

### メッセージ Subscribe シーケンス

```mermaid
sequenceDiagram
    participant Service as サービス (Handler)
    participant Framework as Framework Redis Pub/Sub
    participant Redis as Redis Server

    Service->>Framework: subscribe("channel_name", handler_function)
    Framework->>Redis: SUBSCRIBE channel_name
    loop Message Loop
        Redis-->>Framework: メッセージ受信 (MESSAGE channel_name message_payload)
        Framework->>Framework: メッセージをデシリアライズ
        Framework->>Service: handler_function(message_data)
        Service->>Service: メッセージ処理ロジック
        Service-->>Framework: 処理完了
    end
```

## 7. 設定ファイルの詳細

Redis 接続情報は、既存の `config/server.yaml` またはフレームワーク固有の設定ファイルに以下のように記述することを想定します。

```yaml
# config/server.yaml (例)
framework:
  redis:
    host: localhost
    port: 6379
    db: 0
    password: your_redis_password # 環境変数での管理を推奨
    # connection_timeout: 5
    # socket_timeout: 5
```

フレームワークの Redis 接続マネージャーは、この設定を読み込んで接続を確立します。

## 8. 課題・検討事項

- **メッセージの信頼性**: Redis Pub/Sub はメッセージの永続性や配信保証がありません。メッセージの消失が許容できない場合は、Redis Streams や他のメッセージキューシステムの検討が必要です。
- **スケーラビリティ**: Subscriber が多い場合やメッセージ量が多い場合のスケーラビリティを考慮する必要があります。Redis Cluster の利用や、Subscriber のコンシューマーグループ化（Redis Streams の方が適している）などが考えられます。
- **セキュリティ**: Redis への接続認証（パスワード）や、ネットワークレベルでのアクセス制限を適切に行う必要があります。パスワードは設定ファイルにハードコードせず、環境変数やシークレット管理システムを使用します。
- **メッセージの順序**: Redis Pub/Sub はチャネルごとのメッセージ順序を保証しますが、複数のチャネル間や、Subscriber の並列処理においては順序が保証されません。順序が重要な場合は設計上の考慮が必要です。
- **ハンドラーの冪等性**: メッセージが重複して配信される可能性（ネットワーク問題など）を考慮し、ハンドラーは冪等に設計することが望ましいです。
- **監視とロギング**: Redis 接続状態、メッセージ送受信数、エラー発生などを監視・ロギングする仕組みが必要です。

## 9. まとめ

本設計書では、フレームワークに Redis Pub/Sub 機能を追加するための基本的なアーキテクチャ、コンポーネント、機能、および実装上の考慮事項を示しました。この機能を実装することで、マイクロサービス間の非同期連携が容易になり、システム全体の柔軟性とスケーラビリティ向上に貢献できます。実装にあたっては、上記「課題・検討事項」を十分に考慮し、プロジェクトの要件に合った適切な設計・実装を行うことが重要です。
