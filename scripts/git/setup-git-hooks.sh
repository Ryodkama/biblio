#!/bin/bash


echo "----------------------"
echo "Setting up the git"
echo "----------------------"

# gitのコミットメッセージのテンプレートを設定
git config --local commit.template ~/.commit_template

echo "----------------------"
echo "git Setup is complete!"
echo "----------------------"
