# フレームワーク機能

このドキュメントでは、本プロジェクトで使用されているフレームワークの主要な機能について説明します。

## 1. サーバー管理 (`modules/framework/src/server/`)

フレームワークは、サービスの公開 API と内部 API を管理するためのサーバー機能を提供します。

- **`server.py`**: サーバーの主要な実装が含まれています。設定の読み込み、サービスの初期化、公開サーバーおよび内部サーバーの起動を行います。
  - `Server.create()`: サーバーインスタンスを作成し、設定を読み込みます。
  - `_load_config()`: YAML ファイルまたは環境変数からサーバー設定を読み込みます。
  - `load_service_configs()`: 登録されているすべてのサービスの設定を読み込みます。
  - `_initialize_services()`: サービスの依存関係に基づいてサービスを初期化します。
  - `start_public_server()`: 公開 API 用の FastAPI アプリケーションを起動します。
  - `start_internal_server()`: 内部 API 用の FastAPI アプリケーションを起動します。
  - `start_with_options()`: オプションを指定してサーバーを起動します。
  - `_apply_options()`: 起動オプションを設定に適用します。
  - `run()`: サービスの検出からサーバー起動までの一連の処理を実行します。
  - `discover_services()`: `src/server/services.py` からサービスモジュールを読み込み、サービスを検出します。
- **`activator.py`**: サーバーのアクティブ化（起動）を担当する基底クラス (`ServerActivatorBase`) およびその実装 (`PublicServerActivator`, `InternalServerActivator`) を提供します。Uvicorn を使用して FastAPI アプリケーションを実行します。
- **`base.py`**: サーバーの基底クラス (`ServerBase`) を定義します。
- **`config.py`**: サーバー設定を管理するためのデータクラス (`ServerConfig`) を定義します。
- **`params.py`**: サーバー起動時に渡されるパラメータを管理するためのデータクラス (`ServerParams`) を定義します。

## 2. サービスレジストリ (`modules/framework/src/service_registry/`)

サービスレジストリは、プロジェクト内のサービスを登録および管理します。

- **`registry.py`**: サービスを登録し、依存関係を管理するための機能を提供します。
  - `ServiceRegistry.register_service()`: サービスをレジストリに登録するためのデコレータを提供します。
  - `ServiceRegistry.get_all_services()`: 登録されているすべてのサービスを取得します。
  - `ServiceRegistry.get_service()`: 指定された名前のサービスを取得します。
  - `ServiceRegistry.get_service_startup_order()`: サービスの依存関係に基づいた起動順序を取得します。
  - `ServiceRegistry.validate_dependencies()`: サービスの依存関係を検証します。
- **`service.py`**: サービスの基底クラス (`ServiceBase`) およびサービスインターフェース (`ServiceInterface`) を定義します。

## 3. 設定管理 (`modules/framework/src/config/`)

アプリケーション全体の設定を管理するための機能を提供します。

- **`base.py`**: 設定の基底クラス (`BaseConfig`) を定義します。

## 4. ロギング (`modules/framework/src/logging/`)

アプリケーションのロギングに関するユーティリティ機能を提供します。

- **`logging_utils.py`**: ロギング設定に関するユーティリティ関数が含まれています。
- **`uvicorn_patch.py`**: Uvicorn のロギングに関するパッチが含まれている可能性があります。

## 5. データベース統合 (MySQL) (`modules/framework/mysql/`)

MySQL データベースとの統合に関する機能を提供します。

- **`database.py`**: データベース接続に関する機能が含まれている可能性があります。
- **`migration.py`**: Alembic を使用したデータベースマイグレーションに関する機能が含まれている可能性があります。
- **`repository.py`**: リポジトリパターンの実装に関する基底クラスやユーティリティが含まれている可能性があります。
- **`settings.py`**: MySQL 接続設定に関する機能が含まれている可能性があります。
- **`unit_of_work.py`**: Unit of Work パターンの実装に関する機能が含まれている可能性があります。
- **`alembic_template/`**: Alembic のテンプレートファイルが含まれています。

## 6. ベクトルデータベース統合 (Weaviate) (`modules/framework/weaviate/`)

Weaviate ベクトルデータベースとの統合に関する機能を提供します。

- **`weaviate_connector.py`**: Weaviate への接続および操作に関する機能が含まれています。

## 7. コマンドラインインターフェース (`modules/framework/src/cmd.py`)

アプリケーションをコマンドラインから操作するための機能が含まれています。

- **`cmd.py`**: コマンドライン引数の解析や、それに応じたフレームワーク機能の呼び出しを行うエントリポイントとして機能する可能性があります。
