# Makefile

# プロジェクト名
PROJECT_NAME = biblio	
PYTHON = python

SERVICE ?= 
REVISION ?= head
MESSAGE ?= 

MIGRATIONS_CLI =modules/framework/mysql/migration.py

# ネットワークの作成
.PHONY: create-network
create-network:
	@echo "Running network setup..."
	./scripts/setup-docker-network.sh

.PHONY: install
install:
	@echo "Installing Python dependencies..."
	

# セットアップ（ネットワーク作成からコンテナ起動、依存関係のインストールまで）
.PHONY: setup
setup: 
	make create-network
	make git-setup

# ログの確認
.PHONY: docker-logs
docker-logs:
	@echo "Showing Docker logs..."
	docker-compose logs -f

# コンテナを一旦停止
.PHONY: docker-stop
docker-stop:
	@echo "Stopping containers..."
	docker-compose stop

# クリーンアップ（コンテナ、ボリュームを削除）
.PHONY: docker-clean
docker-lean:
	@echo "Cleaning up..."
	docker-compose down --volumes --remove-orphans

.PHONY: git-setup
git-setup:
	@echo "Setting up Git hooks..."
	./scripts/git/setup-git-hooks.sh

# formatter を実行
.PHONY: ruff-format
ruff-format:
	@echo "Running Ruffus format..."
	ruff format .

# linter を実行
.PHONY: ruff-lint
ruff-lint:
	@echo "Running Ruffus lint..."
	ruff check .

# dockerイメージのビルド
.PHONY: docker-build
docker-build:
	./build/docker-build.sh

# mac用のdockerイメージのビルド
.PHONY: docker-build-mac
docker-build-mac:
	DOCKER_DEFAULT_PLATFORM=linux/amd64 ./build/docker-build.sh

.PHONY: setup-local-python-env
setup-local-python-env:
	@echo "Setting up local Python environment..."
	./scripts/setup-local-python-env.sh

.PHONY: remove-local-python-env
remove-local-python-env:
	@echo "Removing local Python environment..."
	rm -rf .venv


.PHONY: migration-init
migration-init:
	@echo "⚙️  Initializing migration settings for $(SERVICE)..."
	$(PYTHON) $(MIGRATIONS_CLI) init $(SERVICE)

# 例) make migration-create SERVICE=article_collector MESSAGE='Add new field'
.PHONY: migration-create
migration-create:
	@if [ -z "$(SERVICE)" ]; then \
		echo "エラー: SERVICE変数が指定されていません"; \
		exit 1; \
	fi
	@if [ -z "$(MESSAGE)" ]; then \
		echo "エラー: MESSAGE変数が指定されていません"; \
		echo "使用例: make migration-create SERVICE=user MESSAGE=\"ユーザーテーブル作成\""; \
		exit 1; \
	fi
	$(PYTHON) $(MIGRATIONS_CLI) create $(SERVICE) --message "$(MESSAGE)"

# マイグレーションを適用
.PHONY: migration-upgrade
migration-upgrade:
	PYTHONPATH=/Users/ryo/workspace/my-project/biblio alembic -c /Users/ryo/workspace/my-project/biblio/src/services/article_collector/infrastructure/migration/alembic.ini revision --autogenerate -m v0.01

# マイグレーションをロールバック
.PHONY: migration-downgrade
migration-downgrade:
	@if [ -z "$(SERVICE)" ]; then \
		echo "エラー: SERVICE変数が指定されていません"; \
		exit 1; \
	fi
	@if [ -z "$(REVISION)" ] || [ "$(REVISION)" = "head" ]; then \
		echo "エラー: ロールバック先のREVISION変数が指定されていないか、適切な値ではありません"; \
		echo "使用例: make migration-downgrade SERVICE=article_collector REVISION=base"; \
		exit 1; \
	fi
	$(PYTHON) -m $(MIGRATIONS_CLI) downgrade $(SERVICE) --revision $(REVISION)

# マイグレーション履歴を表示
.PHONY: migration-history
migration-history:
	@if [ -z "$(SERVICE)" ]; then \
		echo "エラー: SERVICE変数が指定されていません"; \
		echo "使用例: make migration-history SERVICE=article_collector"; \
		exit 1; \
	fi
	$(PYTHON) -m $(MIGRATIONS_CLI) history $(SERVICE)

# 現在適用されているリビジョンを表示
.PHONY: migration-current
migration-current:
	@if [ -z "$(SERVICE)" ]; then \
		echo "エラー: SERVICE変数が指定されていません"; \
		echo "使用例: make migration-current SERVICE=article_collector"; \
		exit 1; \
	fi
	$(PYTHON) -m $(MIGRATIONS_CLI) current $(SERVICE)

# Alembicコマンドを直接実行
.PHONY: migration-direct
migration-direct:
	@if [ -z "$(SERVICE)" ]; then \
		echo "エラー: SERVICE変数が指定されていません"; \
		echo "使用例: make migration-direct SERVICE=article_collector ARGS='stamp head'"; \
		exit 1; \
	fi
	@if [ -z "$(ARGS)" ]; then \
		echo "エラー: ARGS変数が指定されていません"; \
		echo "使用例: make migration-direct SERVICE=article_collector ARGS='stamp head'"; \
		exit 1; \
	fi
	$(PYTHON) -m $(MIGRATIONS_CLI) direct $(SERVICE) "$(ARGS)"

# サーバーを起動する
.PHONY: server-start
server-start:
	@echo "Starting server..."
	$(PYTHON) -m modules.framework.src.cmd server start --workers 2