# ベースイメージとして Python 3.9 を使用
FROM python:3.9-slim

# 作業ディレクトリを作成
WORKDIR /app

# requirements.txt をコンテナにコピー
COPY requirements.txt .

# 必要なパッケージをインストール
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションのコードをコンテナにコピー
COPY . /app

# FastAPI アプリケーションを uvicorn で実行
CMD ["uvicorn", "services.ai_survey.main:app --reload", "--host", "0.0.0.0", "--port", "8000"]