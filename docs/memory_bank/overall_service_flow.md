# Overall Service Flow

このドキュメントでは、本システムの全体的なサービスフロー、特に記事が取得されてから各配信先に通知されるまでの一連の流れについて詳しく説明します。

## 主要なサービス

本システムは、以下の主要なマイクロサービスで構成されます（既存および構想中のサービスを含む）。

1.  **`article_collector`**: RSS フィードからの記事取得、パース、データベースへの保存を担当します。
2.  **AI Processing Service (構想中)**: `article_collector` によって保存された記事を読み込み、AI を用いて要約、タグ付け、重要度判定などの処理を行います。
3.  **Notification Service (構想中)**: AI Processing Service によって処理された記事情報を受け取り、Redis Pub/Sub を介して各配信先（Slack, Line, Discord など）に通知を送信します。

## 全体的なサービスフロー

システム全体の記事処理フローは、以下のステップで進行します。

```mermaid
sequenceDiagram
    participant RSS_Feeds as 外部RSSフィード
    participant Article_Collector as article_collector Service
    participant Database as MySQL Database
    participant Redis as Redis Pub/Sub
    participant AI_Service as AI Processing Service
    participant Notification_Service as Notification Service
    participant Slack_API as Slack API
    participant Line_API as Line API
    participant Discord_API as Discord API

    RSS_Feeds -->> Article_Collector: 記事データを提供 (Pull/Fetch)
    Article_Collector ->> Database: 記事を保存 (重複排除)
    Article_Collector ->> Redis: "新しい記事イベント"をPublish
    Redis -->> AI_Service: "新しい記事イベント"をSubscribe
    AI_Service ->> Database: 新しい記事データを取得
    AI_Service ->> AI_Service: 記事のAI処理 (要約, タグ, 重要度)
    AI_Service ->> Redis: "記事処理完了イベント"をPublish (処理結果を含む)
    Redis -->> Notification_Service: "記事処理完了イベント"をSubscribe
    Notification_Service ->> Notification_Service: 配信メッセージを生成
    Notification_Service ->> Slack_API: Slackに通知を送信
    Notification_Service ->> Line_API: Lineに通知を送信
    Notification_Service ->> Discord_API: Discordに通知を送信
```

### フローの詳細ステップ

1.  **記事の取得**: `article_collector` サービスは、設定された外部 RSS フィードから定期的に、または手動トリガーにより記事データを取得します。これには `RSSFetcher` コンポーネントが使用されます。
2.  **記事の保存**: 取得された記事データはパースされ、`article_collector` サービスの内部ロジック（`ArticleService`など）によって重複が排除された後、MySQL データベースに保存されます。
3.  **新しい記事イベントの Publish**: `article_collector` サービスは、新しい記事がデータベースに保存されるたびに、Redis Pub/Sub チャネルに「新しい記事イベント」を Publish します。このイベントには、新しく保存された記事の ID やその他の関連情報が含まれます。
4.  **AI 処理サービスの Subscribe**: 構想中の AI Processing Service は、Redis の「新しい記事イベント」チャネルを Subscribe しています。新しいイベントを受信すると、対応する記事 ID を使用してデータベースから記事データを取得します。
5.  **AI による記事処理**: AI Processing Service は、取得した記事コンテンツに対して、要約生成、関連タグの抽出、重要度の判定などの AI 処理を実行します。
6.  **記事処理完了イベントの Publish**: AI 処理が完了すると、AI Processing Service は処理結果（要約、タグ、重要度など）を含む「記事処理完了イベント」を別の Redis Pub/Sub チャネルに Publish します。
7.  **配信サービスの Subscribe**: 構想中の Notification Service は、Redis の「記事処理完了イベント」チャネルを Subscribe しています。新しいイベントを受信すると、含まれている処理結果を基に、各配信プラットフォーム向けの通知メッセージを生成します。
8.  **各プラットフォームへの通知**: Notification Service は、生成した通知メッセージを、Slack, Line, Discord などの各プラットフォームが提供する外部 API に送信します。これにより、ユーザーは新しい記事とその AI 処理結果を受け取ることができます。

## サービス間連携の原則

このフローでは、サービス間の連携に主に非同期メッセージング（Redis Pub/Sub）を採用しています。これにより、以下のメリットが得られます。

- **疎結合**: 各サービスは特定の相手サービスを知る必要がなく、イベントを Publish/Subscribe するだけで連携できます。
- **スケーラビリティ**: 各サービスは独立してスケーリングでき、メッセージキューが負荷を吸収します。
- **耐障害性**: あるサービスが一時的に停止しても、メッセージは Redis に保持されるため、サービス復旧後に処理が継続されます。

必要に応じて、記事データの取得など、特定の同期的なやり取りには REST API も併用される可能性がありますが、主要なイベント通知には Pub/Sub パターンが推奨されます。

## オーケストレーションの検討 (マネージドサーバー)

システム全体の処理フローを管理するために、中央のマネージドサーバー（オーケストレーター）を導入するアプローチも考えられます。このアプローチでは、オーケストレーターが各サービスの完了イベントを Subscribe し、次の処理ステップをトリガーします。

### アプローチの概念

1.  **`article_collector`**: 記事の取得・保存後、「記事保存完了イベント」を Publish します。
2.  **Managed Server (Orchestrator)**: 「記事保存完了イベント」を Subscribe し、AI Processing Service に記事 ID を渡して処理の開始を指示します（例: サービス呼び出し、または AI Processing Service が Subscribe する別のキューにメッセージを送信）。
3.  **AI Processing Service**: 記事の AI 処理を完了後、「AI 処理完了イベント」を Publish します。
4.  **Managed Server (Orchestrator)**: 「AI 処理完了イベント」を Subscribe し、Notification Service に処理結果を渡して通知の送信を指示します。
5.  **Notification Service**: 通知を各プラットフォームに送信します。

### メリット

- **処理フローの可視性**: 全体の処理フローが一元管理されるため、現在の処理状況やボトルネックを把握しやすくなります。
- **制御性**: エラー発生時のリトライロジックや補償トランザクションなど、複雑なワークフロー制御をオーケストレーターに集約できます。
- **サービスロジックの単純化**: 各サービスは自身のタスクの完了を通知するだけでよく、次にどのサービスが実行されるかを知る必要がありません。

### デメリット

- **中央集権化**: オーケストレーター自体が単一障害点となる可能性があります。高可用性の考慮が必要です。
- **複雑さ**: オーケストレーター自体の設計、実装、運用が複雑になる可能性があります。
- **結合**: サービスはオーケストレーターに依存することになります。

### コレオグラフィーとの比較

- **コレオグラフィー (現在のフロー案)**: サービスがイベントを Publish し、他のサービスが Subscribe する分散型のパターン。疎結合性が高いが、全体のフロー把握が難しい場合があります。
- **オーケストレーション**: 中央のコンポーネントがフローを制御する集中型のパターン。フローの管理は容易ですが、オーケストレーターへの依存が発生します。

どちらのアプローチを選択するかは、システムの複雑さ、チームの経験、運用体制などを考慮して決定する必要があります。シンプルなフローであればコレオグラフィーが適している場合が多く、複雑な多段階フローであればオーケストレーションが有効な場合があります。本プロジェクトの初期段階では、コレオグラフィーパターンから開始し、必要に応じてオーケストレーションの導入を検討することも可能です。

### オーケストレーターの実装技術

マネージドサーバー（オーケストレーター）を実装するための技術にはいくつかの選択肢があります。

1.  **カスタムコードとして開発**:

    - **概要**: プロジェクト内で独自のサービスとしてオーケストレーターを開発します。Python で実装する場合、FastAPI やその他の軽量フレームワークを使用して、イベントの Subscribe、サービスの呼び出し（REST API またはメッセージ送信）、状態管理などのロジックを記述します。
    - **メリット**: プロジェクトの特定のニーズに合わせて完全にカスタマイズ可能です。既存の技術スタック（Python）を活用できます。
    - **デメリット**: ワークフローの状態管理、エラーハンドリング、リトライ、冪等性などの複雑なロジックを自前で実装する必要があります。開発コストと運用負担が増加する可能性があります。
    - **このプロジェクトへの適用**: フローが比較的シンプルであれば、カスタムコードでの実装も現実的です。Redis Pub/Sub をトリガーとして、各サービスへの REST API 呼び出しやメッセージ送信を行うシンプルなオーケストレーターを構築できます。

2.  **ワークフローエンジンを利用**:
    - **概要**: Cadence, Temporal, Apache Airflow, AWS Step Functions, Azure Logic Apps, Google Cloud Workflows などの既存のワークフローエンジンを利用します。これらのエンジンは、ワークフロー定義、状態管理、タスクの実行、エラー処理、監視などの機能を包括的に提供します。
    - **メリット**: 複雑なワークフロー管理機能が組み込まれているため、開発の手間を大幅に削減できます。スケーラビリティや信頼性が高いものが多いです。
    - **デメリット**: ワークフローエンジンの学習コストや導入・運用コストがかかる場合があります。特定のエンジンに依存することになります。
    - **このプロジェクトへの適用**: フローがより複雑になったり、厳密な状態管理やエラー処理が必要になったりする場合に有効です。Python SDK を提供しているエンジン（例: Temporal, Cadence）を選択すれば、既存の技術スタックとの親和性も高くなります。

どちらのアプローチを選択するかは、プロジェクトの現在の規模と将来的な複雑さの見込み、チームの経験、運用リソースなどを総合的に考慮して判断することが重要です。初期段階ではカスタムコードでシンプルに開始し、必要に応じてワークフローエンジンへの移行を検討するのも一つの方法です。
