#!/bin/bash

# スクリプトを実行する前にエラーが発生した場合に終了
set -e

echo "--------------------------"
echo "Setting up  docker network"
echo "--------------------------"


# 必要なネットワークがすでに存在するか確認して、存在しない場合のみ作成
if ! docker network ls | grep -q "backend-network"; then
  echo "Creating backend network..."
  docker network create backend
else
  echo "Network backend already exists, skipping creation."
fi