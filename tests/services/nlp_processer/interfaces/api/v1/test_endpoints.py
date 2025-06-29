import time
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.services.nlp_processer.domain.entities.article import Article
from src.services.nlp_processer.interfaces.api.v1.process_article import public_router


@pytest.fixture
def app() -> FastAPI:
    """テスト用のFastAPIアプリケーションを作成"""
    app = FastAPI()
    app.include_router(public_router)

    # モックの設定状態を追加
    app.state.config = {
        "nlp_processer": MagicMock(
            gemini_api_key="test_api_key",
            model="gemini-2.0-flash",
        ),
    }
    return app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """テストクライアントを作成"""
    return TestClient(app)


class TestNLPProcessorEndpoints:
    """NLPプロセッサーエンドポイントのテストクラス"""

    TEST_ARTICLE_URL = "https://example-tech-blog.com/python-performance-tips"

    def test_process_article_without_cache(self, client: TestClient) -> None:
        """キャッシュなしでの記事処理テスト"""
        with patch("src.services.nlp_processer.application.v1.services.nlp_process.UrlScraper") as mock_scraper, \
             patch("src.services.nlp_processer.application.v1.services.nlp_process.GeminiClient") as mock_gemini, \
             patch("src.services.nlp_processer.interfaces.api.v1.process_article.CacheService") as mock_cache:

            # キャッシュが空の状態をセットアップ
            mock_cache_instance = MagicMock()
            mock_cache_instance.get_content_cache.return_value = None
            mock_cache_instance.get_nlp_result_cache.return_value = None
            mock_cache.return_value = mock_cache_instance

            # UrlScraperのモック設定
            mock_scraper_instance = MagicMock()
            from src.services.nlp_processer.domain.entities.article import Article
            mock_article = Article(
                title="Python高速化テクニック集",
                content="Pythonのパフォーマンスを向上させるための実践的なテクニックを紹介します。",
            )
            mock_scraper_instance.extract_title_and_content.return_value = mock_article
            mock_scraper.return_value = mock_scraper_instance

            # GeminiClientのモック設定
            mock_gemini_instance = MagicMock()
            mock_response = MagicMock()
            mock_response.parsed.summary = "Python高速化技術の解説記事"
            mock_response.parsed.tags = ["Python", "パフォーマンス", "技術"]
            mock_gemini_instance.nlp_process.return_value = mock_response
            mock_gemini.return_value = mock_gemini_instance

            # APIエンドポイントを呼び出し
            response = client.post("/process_article", json={"url": self.TEST_ARTICLE_URL})

            # レスポンスの検証
            assert response.status_code == 200
            data = response.json()

            assert "summary" in data
            assert "tags" in data
            assert data["summary"] == "Python高速化技術の解説記事"
            assert data["tags"] == ["Python", "パフォーマンス", "技術"]

    def test_process_article_with_cache_hit(self, client: TestClient) -> None:
        """完全キャッシュヒット時のテスト"""
        with patch("src.services.nlp_processer.application.v1.services.nlp_process.UrlScraper") as mock_scraper, \
             patch("src.services.nlp_processer.application.v1.services.nlp_process.GeminiClient") as mock_gemini, \
             patch("src.services.nlp_processer.interfaces.api.v1.process_article.CacheService") as mock_cache:

            # 両方のキャッシュがヒットする状態をセットアップ
            mock_cache_instance = MagicMock()
            mock_cache_instance.get_content_cache.return_value = {
                "title": "キャッシュされたタイトル",
                "content": "キャッシュされたコンテンツ",
            }
            mock_cache_instance.get_nlp_result_cache.return_value = {
                "summary": "キャッシュされた要約",
                "tags": ["キャッシュ", "高速化"],
            }
            mock_cache.return_value = mock_cache_instance

            response = client.post("/process_article", json={"url": self.TEST_ARTICLE_URL})

            assert response.status_code == 200
            data = response.json()

            # キャッシュされた結果が返される
            assert data["summary"] == "キャッシュされた要約"
            assert data["tags"] == ["キャッシュ", "高速化"]

            # キャッシュヒットなので外部APIは呼ばれない
            mock_scraper.assert_not_called()
            mock_gemini.assert_not_called()

    def test_cache_performance_comparison(self, client: TestClient) -> None:
        """キャッシュ有無による処理時間の比較テスト"""
        with patch("src.services.nlp_processer.application.v1.services.nlp_process.UrlScraper") as mock_scraper, \
             patch("src.services.nlp_processer.application.v1.services.nlp_process.GeminiClient") as mock_gemini, \
             patch("src.services.nlp_processer.interfaces.api.v1.process_article.CacheService") as mock_cache:

            # 1回目: キャッシュなし(遅い処理をシミュレート)
            mock_cache_instance = MagicMock()
            mock_cache_instance.get_content_cache.return_value = None
            mock_cache_instance.get_nlp_result_cache.return_value = None
            mock_cache.return_value = mock_cache_instance

            # 遅い処理をシミュレート
            def slow_extract() -> Article:
                time.sleep(0.1)  # 100ms のスクレイピング時間をシミュレート
                return Article(title="テスト記事", content="テストコンテンツ")

            def slow_nlp_process(*_args: object, **_kwargs: object) -> MagicMock:
                time.sleep(0.2)  # 200ms のGemini処理時間をシミュレート
                mock_response = MagicMock()
                mock_response.parsed.summary = "遅い処理での要約"
                mock_response.parsed.tags = ["遅い", "処理"]
                return mock_response

            mock_scraper_instance = MagicMock()
            mock_scraper_instance.extract_title_and_content.side_effect = slow_extract
            mock_scraper.return_value = mock_scraper_instance

            mock_gemini_instance = MagicMock()
            mock_gemini_instance.nlp_process.side_effect = slow_nlp_process
            mock_gemini.return_value = mock_gemini_instance

            # 1回目の処理時間測定
            start_time = time.time()
            response1 = client.post("/process_article", json={"url": self.TEST_ARTICLE_URL})
            first_duration = time.time() - start_time

            assert response1.status_code == 200

            # 2回目: フルキャッシュヒット(高速)
            mock_cache_instance.get_content_cache.return_value = {
                "title": "キャッシュされた記事",
                "content": "キャッシュされたコンテンツ",
            }
            mock_cache_instance.get_nlp_result_cache.return_value = {
                "summary": "キャッシュされた要約",
                "tags": ["高速", "キャッシュ"],
            }

            # 2回目の処理時間測定
            start_time = time.time()
            response2 = client.post("/process_article", json={"url": self.TEST_ARTICLE_URL})
            second_duration = time.time() - start_time

            assert response2.status_code == 200

            # キャッシュヒット時の方が高速であることを確認
            assert second_duration < first_duration * 0.1  # 10分の1以下の時間

            print(f"キャッシュなし: {first_duration:.3f}秒")
            print(f"キャッシュあり: {second_duration:.3f}秒")
            print(f"高速化率: {(first_duration / second_duration):.1f}倍")

    def test_cache_stats_endpoint(self, client: TestClient) -> None:
        """キャッシュ統計エンドポイントのテスト"""
        with patch("src.services.nlp_processer.interfaces.api.v1.process_article.CacheService") as mock_cache:
            mock_cache_instance = MagicMock()
            mock_stats = {
                "status": "enabled",
                "connection": True,
                "used_memory": "1.5M",
                "connected_clients": 2,
                "content_cache_entries": 10,
                "nlp_result_cache_entries": 5,
            }
            mock_cache_instance.get_cache_stats.return_value = mock_stats
            mock_cache.return_value = mock_cache_instance

            response = client.get("/cache/stats")

            assert response.status_code == 200
            data = response.json()

            assert data == mock_stats
            assert data["content_cache_entries"] == 10
            assert data["nlp_result_cache_entries"] == 5

    def test_cache_clear_endpoint(self, client: TestClient) -> None:
        """キャッシュクリアエンドポイントのテスト"""
        with patch("src.services.nlp_processer.interfaces.api.v1.process_article.CacheService") as mock_cache:
            mock_cache_instance = MagicMock()
            mock_cache_instance.clear_cache.return_value = 15
            mock_cache.return_value = mock_cache_instance

            response = client.delete("/cache/clear")

            assert response.status_code == 200
            data = response.json()

            assert data["deleted_entries"] == 15
            assert "pattern" in data

    def test_error_handling_with_invalid_url(self, client: TestClient) -> None:
        """無効URLでのエラーハンドリングテスト"""
        with patch("src.services.nlp_processer.application.v1.services.nlp_process.UrlScraper") as mock_scraper, \
             patch("src.services.nlp_processer.interfaces.api.v1.process_article.CacheService") as mock_cache:

            # キャッシュなしの状態
            mock_cache_instance = MagicMock()
            mock_cache_instance.get_content_cache.return_value = None
            mock_cache.return_value = mock_cache_instance

            # URLスクレイピングでエラーが発生する状況をシミュレート
            mock_scraper_instance = MagicMock()
            mock_scraper_instance.extract_title_and_content.side_effect = Exception("404 Not Found")
            mock_scraper.return_value = mock_scraper_instance

            request_data = {"url": "https://invalid-domain.example.com/not-found"}

            response = client.post("/process_article", json=request_data)

            # エラーが適切に処理されているかを確認
            assert response.status_code == 500


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
