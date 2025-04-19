import inspect
import logging
from typing import ClassVar

from modules.framework.src.service_registry.service import BibService

logger = logging.getLogger(__name__)


class ServiceRegistry:
    """サービスレジストリ"""

    _services: ClassVar[dict[str, type[BibService]]] = {}
    _pending_services: ClassVar[list[type[BibService]]] = []  # 登録待ちのサービス

    @classmethod
    def register(cls, service_class: type[BibService]) -> None:
        """サービスクラスを登録"""
        try:
            service_name = service_class.get_service_name()
            cls._services[service_name] = service_class
            logger.info("Registered service: %s", service_name)
        except (AttributeError, ValueError):
            # 登録に失敗した場合は保留リストに追加
            logger.warning(
                "Delayed registration for %s",
                service_class.__name__,
            )
            cls._pending_services.append(service_class)

    @classmethod
    def finish_registration(cls) -> None:
        """保留中のサービスの登録を完了する"""
        for service_class in list(cls._pending_services):
            try:
                # 設定を読み込む
                service_class.load_config_from_yaml()
                service_name = service_class.get_service_name()

                # 登録
                cls._services[service_name] = service_class
                cls._pending_services.remove(service_class)
                logger.info("Registered pending service: %s", service_name)
            except Exception:
                logger.exception(
                    "Failed to register service %s",
                    service_class.__name__,
                )

    @classmethod
    def get_service(cls, service_name: str) -> BibService | None:
        """サービス名からサービスクラスを取得"""
        return cls._services.get(service_name)

    @classmethod
    def get_all_services(cls) -> dict[str, type[BibService]]:
        """すべての登録されたサービスを取得"""
        # 保留中のサービスを登録完了する
        cls.finish_registration()
        return cls._services

    @classmethod
    def get_service_dependencies(cls, service_name: str) -> list[str]:
        """サービスの依存関係を取得"""
        service_class = cls.get_service(service_name)
        if not service_class or not service_class.get_config():
            return []
        return service_class.get_config().dependencies

    @classmethod
    def validate_dependencies(cls) -> list[str]:
        """依存関係の妥当性を検証"""
        errors = []

        for service_name, service_class in cls._services.items():
            if not service_class.get_config():
                continue

            # 依存関係のチェック
            for dep_name in service_class.get_config().dependencies:
                dep_service = cls.get_service(dep_name)
                if not dep_service:
                    errors.append("Service %s depends on unknown service %s", service_name, dep_name)

        return errors

    @classmethod
    def get_service_startup_order(cls) -> list[str]:
        """サービスの起動順序を計算"""
        # トポロジカルソートのための準備
        graph: dict[str, list[str]] = {}
        for service_name, service_class in cls._services.items():
            if service_class.get_config():
                graph[service_name] = service_class.get_config().dependencies
            else:
                graph[service_name] = []

        # トポロジカルソート
        visited: set[str] = set()
        temp: set[str] = set()
        order: list[str] = []

        def visit(node: str) -> None:
            """トポロジカルソートの再帰関数"""
            if node in temp:
                # 循環依存検出
                raise ValueError("Circular dependency detected involving service " + node)
            if node in visited:
                return

            temp.add(node)

            # 依存サービスを先に訪問
            for dep in graph.get(node, []):
                if dep in graph:  # 有効なサービスのみ
                    visit(dep)

            temp.remove(node)
            visited.add(node)
            order.append(node)

        # 全ノードを訪問
        for node in graph:
            if node not in visited:
                visit(node)

        # 順序を反転
        return order[::-1]


# デコレータを定義
def register_service(cls: type[BibService]) -> type[BibService]:
    """BibServiceクラスをレジストリに登録するデコレータ"""
    if inspect.isclass(cls) and issubclass(cls, BibService):
        logger.info("Registering service: %s", cls.__name__)
        ServiceRegistry.register(cls)
    return cls
