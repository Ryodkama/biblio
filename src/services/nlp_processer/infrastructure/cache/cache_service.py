import hashlib
import json
import logging
from typing import Any

import redis

logger = logging.getLogger(__name__)

# 定数
CONTENT_PREVIEW_LENGTH = 100


class CacheService:
    """NLP処理結果のキャッシュを管理するサービスクラス"""

    def __init__(self, redis_host: str = "localhost", redis_port: int = 6379, redis_db: int = 0) -> None:
        """
        Redisキャッシュサービスを初期化

        Args:
            redis_host: Redisホスト名
            redis_port: Redisポート番号
            redis_db: Redis DB番号

        """
        try:
            self.redis_client = redis.Redis(
                host=redis_host,
                port=redis_port,
                db=redis_db,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
            # 接続テスト
            self.redis_client.ping()
            logger.info("Redis connection established successfully")
        except (redis.ConnectionError, redis.TimeoutError) as e:
            logger.warning("Redis connection failed: %s. Cache will be disabled.", e)
            self.redis_client = None

    def _generate_key(self, prefix: str, data: str) -> str:
        """
        キャッシュキーを生成する

        Args:
            prefix: キーのプレフィックス
            data: ハッシュ化するデータ

        Returns:
            生成されたキャッシュキー

        """
        data_hash = hashlib.sha256(data.encode("utf-8")).hexdigest()[:16]
        return f"{prefix}:{data_hash}"

    def get_content_cache(self, url: str) -> dict[str, Any] | None:
        """
        URLに対応するスクレイピング結果をキャッシュから取得

        Args:
            url: 記事のURL

        Returns:
            キャッシュされたコンテンツ(title, content)またはNone

        """
        if not self.redis_client:
            return None

        cache_key = self._generate_key("content", url)
        try:
            cached_data = self.redis_client.get(cache_key)
            if cached_data:
                logger.info("Content cache hit for URL: %s", url[:50])
                return json.loads(cached_data)
        except (redis.RedisError, json.JSONDecodeError) as e:
            logger.warning("Failed to retrieve content cache: %s", e)
        return None

    def set_content_cache(self, url: str, title: str, content: str, ttl: int = 86400) -> None:
        """
        URLに対応するスクレイピング結果をキャッシュに保存

        Args:
            url: 記事のURL
            title: 記事のタイトル
            content: 記事のコンテンツ
            ttl: キャッシュの有効期限(秒)、デフォルト24時間

        """
        if not self.redis_client:
            return

        cache_key = self._generate_key("content", url)
        cache_data = {"title": title, "content": content}

        try:
            self.redis_client.setex(cache_key, ttl, json.dumps(cache_data, ensure_ascii=False))
            logger.info("Content cached for URL: %s", url[:50])
        except redis.RedisError as e:
            logger.warning("Failed to set content cache: %s", e)

    def get_nlp_result_cache(self, content: str) -> dict[str, Any] | None:
        """
        コンテンツに対応するNLP処理結果をキャッシュから取得

        Args:
            content: 記事のコンテンツ

        Returns:
            キャッシュされたNLP結果(summary, tags)またはNone

        """
        if not self.redis_client:
            return None

        cache_key = self._generate_key("nlp_result", content)
        try:
            cached_data = self.redis_client.get(cache_key)
            if cached_data:
                logger.info("NLP result cache hit for content hash: %s", cache_key)
                return json.loads(cached_data)
        except (redis.RedisError, json.JSONDecodeError) as e:
            logger.warning("Failed to retrieve NLP result cache: %s", e)
        return None

    def set_nlp_result_cache(self, content: str, summary: str, tags: list[str], ttl: int = 604800) -> None:
        """
        コンテンツに対応するNLP処理結果をキャッシュに保存

        Args:
            content: 記事のコンテンツ
            summary: 生成された要約
            tags: 生成されたタグリスト
            ttl: キャッシュの有効期限(秒)、デフォルト7日間

        """
        if not self.redis_client:
            return

        cache_key = self._generate_key("nlp_result", content)
        cache_data = {"summary": summary, "tags": tags}

        try:
            self.redis_client.setex(cache_key, ttl, json.dumps(cache_data, ensure_ascii=False))
            logger.info("NLP result cached for content hash: %s", cache_key)
        except redis.RedisError as e:
            logger.warning("Failed to set NLP result cache: %s", e)

    def clear_cache(self, pattern: str | None = None) -> int:
        """
        キャッシュをクリアする

        Args:
            pattern: 削除するキーのパターン(Noneの場合は全てのNLPキャッシュを削除)

        Returns:
            削除されたキーの数

        """
        if not self.redis_client:
            return 0

        try:
            if pattern is None:
                pattern = "content:*"
            keys = self.redis_client.keys(pattern)
            if keys:
                deleted_count = self.redis_client.delete(*keys)
                logger.info("Cleared %d cache entries with pattern: %s", deleted_count, pattern)
                return deleted_count
        except redis.RedisError as e:
            logger.warning("Failed to clear cache: %s", e)
            return 0

    def get_cache_contents(self, limit: int = 10) -> dict[str, Any]:
        """
        キャッシュの実際の内容を取得

        Args:
            limit: 取得する最大エントリ数

        Returns:
            キャッシュの内容

        """
        if not self.redis_client:
            return {"status": "disabled", "contents": []}

        try:
            content_keys = self.redis_client.keys("content:*")[:limit]
            nlp_keys = self.redis_client.keys("nlp_result:*")[:limit]

            content_entries = []
            for key in content_keys:
                try:
                    value = self.redis_client.get(key)
                    ttl = self.redis_client.ttl(key)
                    if value:
                        data = json.loads(value)
                        title = data.get("title", "")
                        content_entries.append(
                            {
                                "key": key,
                                "title": title[:CONTENT_PREVIEW_LENGTH] + "..." if len(title) > CONTENT_PREVIEW_LENGTH else title,
                                "content_length": len(data.get("content", "")),
                                "ttl_seconds": ttl if ttl > 0 else "永続化",
                            },
                        )
                except (json.JSONDecodeError, redis.RedisError):
                    continue

            nlp_entries = []
            for key in nlp_keys:
                try:
                    value = self.redis_client.get(key)
                    ttl = self.redis_client.ttl(key)
                    if value:
                        data = json.loads(value)
                        summary = data.get("summary", "")
                        nlp_entries.append(
                            {
                                "key": key,
                                "summary": summary[:CONTENT_PREVIEW_LENGTH] + "..." if len(summary) > CONTENT_PREVIEW_LENGTH else summary,
                                "tags": data.get("tags", []),
                                "ttl_seconds": ttl if ttl > 0 else "永続化",
                            },
                        )
                except (json.JSONDecodeError, redis.RedisError):
                    continue

            return {
                "status": "enabled",
                "content_cache": {
                    "count": len(content_entries),
                    "entries": content_entries,
                },
                "nlp_result_cache": {
                    "count": len(nlp_entries),
                    "entries": nlp_entries,
                },
            }
        except redis.RedisError as e:
            logger.warning("Failed to get cache contents: %s", e)
            return {"status": "error", "error": str(e), "contents": []}

    def get_cache_stats(self, include_contents: bool = False, content_limit: int = 5) -> dict[str, Any]:
        """
        キャッシュの統計情報を取得

        Args:
            include_contents: キャッシュの実際の内容も含めるかどうか
            content_limit: 含めるキャッシュエントリの最大数

        Returns:
            キャッシュの統計情報

        """
        if not self.redis_client:
            return {"status": "disabled", "connection": False}

        try:
            info = self.redis_client.info()
            content_keys = len(self.redis_client.keys("content:*"))
            nlp_keys = len(self.redis_client.keys("nlp_result:*"))

            stats = {
                "status": "enabled",
                "connection": True,
                "used_memory": info.get("used_memory_human", "unknown"),
                "connected_clients": info.get("connected_clients", 0),
                "content_cache_entries": content_keys,
                "nlp_result_cache_entries": nlp_keys,
                "total_cache_entries": content_keys + nlp_keys,
            }

            # キャッシュ内容も含める場合
            if include_contents:
                cache_contents = self.get_cache_contents(limit=content_limit)
                stats["cache_contents"] = cache_contents

        except redis.RedisError as e:
            logger.warning("Failed to get cache stats: %s", e)
            return {"status": "enabled", "connection": False, "error": str(e)}

        else:
            return stats
