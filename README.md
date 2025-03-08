# biblio

## AI 情報収集および通知アプリケーション(修正予定)

このアプリケーションは、AI 関連の情報を自動で収集し、Slack や LINE などの通知サービスを通じてユーザーに提供します。以下に、プロジェクトの設計手順とディレクトリ構成を示します。

## 主要技術

- **Python**: アプリケーションの主要なプログラミング言語
- **Docker**: コンテナ化による環境構築
- **Kubernetes**: コンテナのオーケストレーション
- **Google Cloud Platform (GCP)**: クラウドサービスの利用
- **Slack API**: 通知サービスの一つ
- **LINE Messaging API**: 通知サービスの一つ

## ディレクトリ構成

プロジェクトのディレクトリ構造は以下の通りです。

```plaintext
# プロジェクト構造

プロジェクトのディレクトリ構造は以下の通りです。

```

# プロジェクト構造

このプロジェクトは、アプリケーションをモジュール化し、層ごとに責任を分割する設計を採用しています。以下はディレクトリ構造の概要です。

## ルートディレクトリ

- **`README.md`**: プロジェクトの概要やセットアップ手順などの情報が記載されています。
- **`build/`**: Docker ファイルなど、ビルドに関連する設定ファイルが格納されています。
  - **`Dockerfile`**: アプリケーションのコンテナイメージをビルドするためのファイルです。
- **`cmd/`**: エントリーポイントやコマンドラインの処理を担当するコードが格納されるディレクトリです（未使用の場合もあります）。
- **`configs/`**: 設定ファイルを格納するディレクトリです。アプリケーションの設定値や環境変数が含まれます。
  - **`config.py`**: アプリケーションの共通設定が記載されています。
- **`deployments/`**: デプロイ関連の設定ファイルを格納します。Kubernetes や Docker 関連の設定が含まれます。
- **`docker-compose.yaml`**: 開発環境でのコンテナの構成を記述したファイルです。
- **`docs/`**: ドキュメントを格納するディレクトリです。プロジェクトの詳細や技術的な仕様が含まれます。
- **`requirements.txt`**: Python の依存パッケージを記述したファイルです。
- **`scripts/`**: マイグレーションスクリプトやバッチ処理用のスクリプトが格納されるディレクトリです。

## `src/` (アプリケーションのソースコード)

## `tests/` (テスト)

- プロジェクト内で使用されるユニットテストや統合テストが含まれます。

### 各コンポーネントの役割

# 開発環境の構築

## 共通

1. **必要なパッケージをインストールする**

   ```bash
   # 開発に必要なツールをインストールします。
    make setup

    brew install direnv
    # brew install ruff

   # direnvをシェルに設定
   # zshの場合
   echo 'eval "$(direnv hook zsh)"' >> ~/.zshrc
   # bashの場合
   echo 'eval "$(direnv hook zsh)"' >> ~/.bashrc
   ```

2. git の補完設定

   ```bash
   # bashの場合
   # `git-completion.bash` をダウンロード
   curl https://raw.githubusercontent.com/git/git/master/contrib/completion/git-completion.bash -o ~/.git-completion.bash

   # bash 用に `.bashrz` に追加
   echo "autoload -Uz compinit && compinit" >> ~/.bashrc
   echo "source ~/.git-completion.bash" >> ~/.bashrc

   # zshの場合
   echo "autoload -Uz compinit && compinit" >> ~/.zshrc

   # 設定を適用
   source ~/.bashrc
   # or
   source ~/.zshrc
   ```

3. uv をインストールする

   ```bash
   # curlを使ってインストールする
   curl -LsSf https://astral.sh/uv/install.sh | sh
   # or
   brew install uv

   # bash
   echo 'eval "$(uv generate-shell-completion bash)"' >> ~/.bashrc

    # zsh
   echo 'eval "$(uv generate-shell-completion zsh)"' >> ~/.zshrc

   source ~/.bashrc
   source ~/.zshrc

   ```
4. ローカルのPython仮想環境を構築する
   ```bash
   # TODO:.envrc.templateの差分を.envrcに反映するスクリプトを実装したらここは消す
   # ルートディレクトリの.envrcに以下の内容を書き込んでPythonの環境を指定する
   source .venv/bin/activate

   # uvを使ってローカルのPython仮想環境を作り，仮想環境に入ります．
   make setup-local-python-env

   # 仮想環境を削除するコマンド
   make remove-local-python-env
   ```


## devcontainer

1. **GUI 上**

   vscode 上でコンテナを再度開くを選択してください

2. **CLI 上**

   VSCode のコマンドパレットから Dev Containers: Install devcontainer CLI を選択し実行します。

   画面上でパスを指定する許可とパスワードなどを入力して入れてください。

   VSCode からインストールした場合には devcontainer open コマンドが使用できます。

   コマンドパレットの開き方は Windows／Linux では［Ctrl］＋［Shift］＋［P］キー、macOS では［Command］＋［Shift］＋［P］キー

   その後以下のコマンドを実行して devcontainer を起動します。

   ```bash
   # devcontainerを立ち上げる
   devcontainer up --workspace-folder .

   # devcontainerを開く
   devcontainer open .

   # devcontainerに入る
   devcontainer exec --workspace-folder . bash
   ```

3. **devcontainer の閉じ方**

devcontainer を閉じるには左下のリモートウインドウオプションからリモートを閉じるを選択してください。

# Dcokerfile のビルド方法ついて

Dockerfile のビルド方法
イメージ名は biblio-core で固定している．
tag は USERNAME にしている．
USERNAME は.envrc に記述する．

```bash
# mac以外の場合
make docker-build

# macの場合
make docker-build-mac
```
