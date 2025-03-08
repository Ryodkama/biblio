# Makefile

# プロジェクト名
PROJECT_NAME = biblio	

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
