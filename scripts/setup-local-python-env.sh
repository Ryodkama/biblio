
echo "----------------------"
echo "Setting up the local python environment"
echo "----------------------"
# 仮想環境を構築
uv venv --project .  
# pyproject.toml に記載されたパッケージをインストール
uv sync
# 仮想環境を有効化
source .venv/bin/activate
# 仮想環境が適切に動作するか確認
python scripts/local-python-venv/test-local-env.py
# 仮想環境を無効化
deactivate