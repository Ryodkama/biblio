# マイグレーション実行手順

本ドキュメントでは、各サービスごとに SQLAlchemy モデルを定義し、Alembic を使用してデータベースマイグレーションを管理する手順を説明します。

## 設定

- **マイグレーション設定ディレクトリ**: `src/services/[サービス名]/infrastructure/migration`
- **データベース**: MySQL (Docker コンテナで実行)

## 1. モデル定義

各サービスごとに独自のモデルを定義します。

### モデル定義例

```python
# src/services/[サービス名]/infrastructure/models/models.py

from datetime import datetime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, DateTime, ForeignKey, String, Table, Text
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Base の定義
Base = declarative_base()

# モデルの定義
class EntityModel(AsyncAttrs, Base):
    __tablename__ = "entities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    # URLフィールドは MySQL インデックス長制限に注意
    url: Mapped[str] = mapped_column(String(767), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
```

> **注意**: MySQL では UTF-8 文字セットを使用する場合、インデックスのキー長に制限があります（通常は 767 バイト）。UNIQUE インデックスを持つ String フィールドはこの制限内に収める必要があります。

## 2. マイグレーション環境の初期化

各サービスごとにマイグレーション環境を初期化します。

### ラッパースクリプトを使用する方法

```bash
# マイグレーション初期化コマンド
python -m modules.framework.mysql.migration init [サービス名]
```

### 直接 alembic コマンドを使用する方法

```bash
# サービスのマイグレーションディレクトリに移動
cd src/services/[サービス名]/infrastructure/

# alembic 初期化
alembic init migration

# 必要に応じて alembic.ini を編集してデータベース接続情報を設定
vim migration/alembic.ini
```

このコマンドにより、以下のファイルとディレクトリが作成されます:

- `src/services/[サービス名]/infrastructure/migration/alembic.ini`
- `src/services/[サービス名]/infrastructure/migration/env.py`
- `src/services/[サービス名]/infrastructure/migration/script.py.mako`
- `src/services/[サービス名]/infrastructure/migration/versions/` (ディレクトリ)

## 3. マイグレーションファイルの作成

モデル定義に基づいてマイグレーションファイルを作成します。

### ラッパースクリプトを使用する方法

```bash
# 自動生成によるマイグレーションファイル作成
python -m modules.framework.mysql.migration create [サービス名] -m "初期マイグレーション" --autogenerate
```

### 直接 alembic コマンドを使用する方法

```bash
# PYTHONPATH を設定して alembic コマンドを実行
PYTHONPATH=/Users/ryo/workspace/my-project/biblio alembic -c /Users/ryo/workspace/my-project/biblio/src/services/[サービス名]/infrastructure/migration/alembic.ini revision --autogenerate -m "初期マイグレーション"
```

このコマンドで `versions` ディレクトリ内に新しいマイグレーションファイルが生成されます。

## 4. マイグレーションファイルの確認と修正

生成されたマイグレーションファイルを確認し、必要に応じて修正します。

```bash
# 最新のマイグレーションファイルを確認
ls -l src/services/[サービス名]/infrastructure/migration/versions/
```

特に以下の点を確認してください:

- インデックス長制限に関連するフィールド（URL など）
- リレーションシップの設定
- カラム定義が意図通りか

## 5. マイグレーションの実行

マイグレーションを実行してテーブルを作成します。

### ラッパースクリプトを使用する方法

```bash
# マイグレーションの適用
python -m modules.framework.mysql.migration upgrade [サービス名]
```

### 直接 alembic コマンドを使用する方法

```bash
# PYTHONPATH を設定して alembic コマンドを実行
alembic -c ./src/services/[サービス名]/infrastructure/migration/alembic.ini upgrade head
```

## 6. マイグレーション状態の確認

マイグレーションの状態を確認します。

### ラッパースクリプトを使用する方法

```bash
# 現在の状態を確認
python -m modules.framework.mysql.migration current [サービス名]

# マイグレーション履歴を確認
python -m modules.framework.mysql.migration history [サービス名]
```

### 直接 alembic コマンドを使用する方法

```bash
# 現在の状態を確認
alembic -c ./src/services/[サービス名]/infrastructure/migration/alembic.ini current

# マイグレーション履歴を確認
alembic -c ./src/services/[サービス名]/infrastructure/migration/alembic.ini history
```

## 7. データベースの確認

実際に作成されたテーブルを確認します。

```bash
# テーブル一覧の確認
docker exec -it mysql-db mysql -u root -p [サービス名] -e "SHOW TABLES;"

# テーブル構造の確認
docker exec -it mysql-db mysql -u root -p [サービス名] -e "DESCRIBE [テーブル名];"
```

## トラブルシューティング

### マイグレーションの失敗

マイグレーションが失敗した場合は、以下の点を確認してください:

#### モデル定義の問題:

- インデックス長制限違反（UNIQUE インデックスの String フィールドは 767 バイト以下に）
- データ型の互換性
- カラム名の衝突

#### マイグレーション履歴の問題:

##### ラッパースクリプトを使用する方法

```bash
# マイグレーション履歴をリセット
python -m modules.framework.mysql.migration direct [サービス名] "stamp base"
```

##### 直接 alembic コマンドを使用する方法

```bash
# マイグレーション履歴をリセット
alembic -c ./src/services/[サービス名]/infrastructure/migration/alembic.ini stamp base
```

#### データベースのリセット

```bash
# データベースを再作成
docker exec -it mysql-db mysql -u root -p -e "DROP DATABASE IF EXISTS [サービス名]; CREATE DATABASE [サービス名];"
```

#### マイグレーションファイルの手動修正

マイグレーションファイルを直接編集して問題を解決することもできます。

#### マイグレーション履歴とテーブルの不一致

マイグレーション履歴のリセット後、テーブルが残っている場合は手動でテーブルを削除するか、データベースを再作成します。
