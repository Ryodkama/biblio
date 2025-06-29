-- データベース作成スクリプト
-- これは docker-compose.yaml で docker-entrypoint-initdb.d/ にマウントされます

-- 各サービス用のデータベースを作成
CREATE DATABASE IF NOT EXISTS article_collector;
CREATE DATABASE IF NOT EXISTS exercise;

-- ユーザーごとの権限設定（オプション：セキュリティを強化したい場合）
-- CREATE USER IF NOT EXISTS 'article_user'@'%' IDENTIFIED BY 'article_password';
-- CREATE USER IF NOT EXISTS 'exercise_user'@'%' IDENTIFIED BY 'exercise_password';

-- 権限を付与
-- GRANT ALL PRIVILEGES ON article_collector_db.* TO 'article_user'@'%';
-- GRANT ALL PRIVILEGES ON exercise_db.* TO 'exercise_user'@'%';

-- 変更を反映
FLUSH PRIVILEGES;