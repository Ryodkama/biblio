# ベースのPythonバージョン
ARG PY_VERSION="3.12"

# ====== ビルドステージ (Builder) ======
FROM python:${PY_VERSION}-slim-bookworm AS builder
WORKDIR /biblio

# UV設定 (Pythonパッケージ管理)
ENV UV_SYSTEM_PYTHON=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_CACHE_DIR=/root/.cache/uv \
    UV_LINK_MODE=copy

# uvを使用してPythonパッケージをインストール
# Enable bytecode compilation
# Copy from the cache instead of linking since it's a mounted volume
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
RUN --mount=type=cache,target=${UV_CACHE_DIR}  \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project \
    && uv export --frozen --no-dev --format requirements-txt > requirements.txt \
    && uv pip install -r requirements.txt 

# Copy the project into the image
ADD . /biblio

# Sync the project
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen

# ====== 開発環境ステージ (Dev) ======
FROM python:${PY_VERSION}-slim-bookworm AS dev
WORKDIR /biblio
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /biblio/ ./


# 非 root ユーザー作成
ARG USERNAME=vscode
ARG USER_UID=1000
ARG USER_GID=$USER_UID

RUN apt-get update && \
    apt-get install -y sudo curl git vim less direnv gcc ca-certificates && \
    groupadd --gid $USER_GID $USERNAME && \
    useradd -m -s /bin/bash --uid $USER_UID --gid $USER_GID $USERNAME && \
    echo "$USERNAME ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/$USERNAME && \
    chmod 0440 /etc/sudoers.d/$USERNAME && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*



# direnv 設定
RUN echo 'eval "$(direnv hook bash)"' >> /root/.bashrc

# Git補完を有効化
WORKDIR /usr/share/bash-completion/completions
RUN curl -O https://raw.githubusercontent.com/git/git/master/contrib/completion/git-prompt.sh \
    && curl -O https://raw.githubusercontent.com/git/git/master/contrib/completion/git-completion.bash \
    && chmod a+x git*.* \
    && ls -l $PWD/git*.* | awk '{print "source "$9}' >> /home/${USERNAME}/.bashrc

RUN echo "GIT_PS1_SHOWUNTRACKEDFILES=true" >> /home/${USERNAME}/.bashrc
RUN echo 'export PS1="\[\033[01;32m\]\u@\h\[\033[01;33m\] \w \[\033[01;31m\]\$(__git_ps1 \"(%s)\") \\n\[\033[01;34m\]\\$ \[\033[00m\]"' >> /home/${USERNAME}/.bashrc

# Ruffのインストール (コードフォーマット用)
RUN pip install ruff

# ====== 本番環境ステージ (Prod) ======
FROM python:${PY_VERSION}-slim-bookworm AS prod
WORKDIR /biblio
ENV PYTHONUNBUFFERED=1

# ビルド済みの Python パッケージをコピー
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /biblio/ ./

# 追加の設定 (開発者向け設定を省く)
CMD ["bash"]
