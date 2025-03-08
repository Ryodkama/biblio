#!/bin/bash
# 仮想環境を構築
echo "---------------------------------------"
echo "Setting up the local python environment"
echo "---------------------------------------"
uv venv --project .  
# pyproject.toml に記載されたパッケージをインストール
uv sync
# 仮想環境を有効化
echo "------------------------------------"
echo "Local python environment activated!!"
echo "------------------------------------"