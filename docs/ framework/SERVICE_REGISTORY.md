# マイクロサービスレジストリ機能ドキュメント

## 概要

このドキュメントでは、マイクロサービスアーキテクチャにおけるサービスレジストリ機能の使用方法について説明します。この機能により、複数のマイクロサービスを個別に起動したり、一つのアプリケーションとして統合したりすることが可能になります。

## サービスレジストリの主要コンポーネント

1. **ServiceRegister クラス** - 各マイクロサービスのメタデータと機能を管理
2. **api.py と register.py** - API エンドポイントの定義と登録
3. **YAML ベースの設定** - サービスとエンドポイントの構成管理
4. **自動検出メカニズム** - API ルートの自動検出と登録

## ディレクトリ構造

```
biblio/
├── deployments/
│   └── services.yaml           # サービス設定
├── modules/
│   └── framework/
│       └── microservice/
│           └── service_register.py   # サービスレジストリフレームワーク
├── src/
│   ├── main.py                 # 統合サービス起動エントリポイント
│   └── services/
│       ├── service1/
│       │   ├── register.py         # サービス個別の起動エントリポイント
│       │   └── interfaces/
│       │       ├── api.py      # メインAPIエントリポイント
│       │       └── api/        # APIルートディレクトリ
│       │           └── v1/     # APIバージョンディレクトリ
│       │               └── resource_routes.py  # リソース別ルート
│       └── service2/
│           └── ...
```

## 設定ファイル

マイクロサービスの設定は `deployments/services.yaml` で管理します：

```yaml
# サービス設定
services:
  # 記事収集サービス
  article_collector:
    enabled: true # サービスを有効化
    endpoints:
      - path: "/api/foo" # エンドポイントパス
        enabled: true # エンドポイントを有効化
      - path: "/api/fuzz"
        enabled: false # このエンドポイントは無効

  # ユーザーサービス
  user_service:
    enabled: false # サービス全体を無効化
    endpoints:
      - path: "/api/buz"
        enabled: true
```

## サービスレジストリの使用方法

### 1. 新しいマイクロサービスの作成

新しいマイクロサービスを作成する際のステップ：

1. サービスディレクトリを作成
2. API インターフェースを実装
3. サービス設定ファイルに追加

例えば：

```bash
mkdir -p src/services/new_service/interfaces/api/v1
touch src/services/new_service/interfaces/api/v1/resource_routes.py
touch src/services/new_service/interfaces/api.py
touch src/services/new_service/register.py
```

### 2. API エンドポイントの定義

`src/services/new_service/interfaces/api/v1/resource_routes.py`:

```python
from fastapi import APIRouter, HTTPException, Depends

router = APIRouter()

@router.get("/resources")
async def list_resources():
    """リソース一覧を取得"""
    return {"resources": ["item1", "item2"]}

@router.get("/resources/{resource_id}")
async def get_resource(resource_id: str):
    """リソースを取得"""
    return {"id": resource_id, "name": "Sample Resource"}
```

### 3. API エントリポイントの設定

`src/services/new_service/interfaces/api.py`:

```python
from fastapi import APIRouter

# V1 APIルーターをインポート
from src.services.new_service.interfaces.api.v1.resource_routes import router as resource_router_v1

# メインAPIルーター
app = APIRouter()

# V1ルーターをマウント
app.include_router(resource_router_v1, prefix="/v1")
```

### 4. サービス起動ファイルの作成

`src/services/new_service/register.py`:

```python
import os
import uvicorn
from modules.framework.microservice.service_register import ServiceRegister
from src.services.new_service.infrastructure.config import load_config

def create_app():
    """新しいサービスのアプリケーションを作成"""
    config = load_config()

    # サービスレジストラを初期化
    service = ServiceRegister(
        service_name="new_service",
        api_module_path="src.services.new_service.interfaces.api",
        version="1.0.0",
        debug=config.debug
    )

    # アプリケーションを作成
    return service.create_app()

# アプリケーションのインスタンスを作成
app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("SERVICE_PORT", "8000"))
    print(f"Starting new_service on port {port}...")
    uvicorn.run("src.services.new_service.resigter:app", host="0.0.0.0", port=port, reload=True)
```

### 5. サービス設定の追加

`deployments/services.yaml` に新しいサービスの設定を追加：

```yaml
services:
  # 既存のサービス設定...

  # 新しいサービス
  new_service:
    enabled: true
    endpoints:
      - path: "/api/resources"
        enabled: true
```

## 単一サービスとしての起動

個別のサービスとして実行する場合：

```bash
python -m src.services.new_service.main
```

これにより、指定したポート（デフォルト：8000）で新しいサービスが起動します。

## 統合サービスとしての起動

すべてのサービスを単一のアプリケーションとして起動する場合：

```bash
python -m src.main
```

これにより、YAML ファイルで設定されたすべての有効なサービスが単一のアプリケーションとして起動します。

## マルチステージデプロイメント (予定)

開発環境では統合サービスとして、本番環境では個別のサービスとしてデプロイする典型的なパターン：

### 開発環境

```bash
# 統合サービスとして起動
python -m src.main
```

### テスト環境・本番環境（Kubernetes）

```yaml
# article-collector-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: article-collector
spec:
  replicas: 2
  template:
    spec:
      containers:
        - name: article-collector
          image: myapp/article-collector:latest
          command: ["python", "-m", "src.services.article_collector.main"]
          env:
            - name: SERVICE_PORT
              value: "8000"
```

## プログラム的にサービスを管理

プログラムからサービスを管理する例：

```python
from modules.framework.microservice.service_register import ServiceRegister

# サービスの作成
service = ServiceRegister(
    service_name="custom_service",
    api_module_path="path.to.api.module",
    version="1.0.0"
)

# カスタム設定の適用
service.setup_database(setup_db_function)

# アプリケーションの生成
app = service.create_app()
```

## エラーハンドリングとデバッグ

サービス起動時に問題が発生した場合のデバッグ方法：

1. ログレベルを DEBUG に設定

   ```bash
   python -m src.main --log-level debug
   ```

2. 特定のサービスだけをデバッグモードで起動

   ```bash
   python -m src.services.problematic_service.main --log-level debug
   ```

3. API ルートが正しく登録されているか確認
   ```bash
   curl http://localhost:8000/api/サービス名/health
   ```

## ポイント

ServiceRegister フレームワークを使用することで、以下のメリットがあります：

- 柔軟なマイクロサービスのデプロイメント（単一または複数）
- 標準化された構造によるサービス開発の効率化
- 動的な API ルート管理
- 環境に合わせた設定の柔軟性
- 開発からプロダクションまでのシームレスな移行
