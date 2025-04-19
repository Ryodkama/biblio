import asyncio

import typer

from modules.framework.src.logging.logging_utils import setup_logging
from modules.framework.src.server.server import Server, discover_services
from modules.framework.src.service_registry.registry import ServiceRegistry

app = typer.Typer()
server_app = typer.Typer()
app.add_typer(server_app, name="server")


@server_app.command("start")
def start_server(
    config_file: str = typer.Option(None, "--config", "-c", help="設定ファイルのパス"),
    service: list[str] = typer.Option(None, "--service", "-s", help="起動するサービス名"),
    log_level: str = typer.Option("info", "--log-level", "-l", help="ログレベル"),
    public: bool = typer.Option(True, "--public/--no-public", help="公開サービスの有効化"),
    internal: bool = typer.Option(True, "--internal/--no-internal", help="内部サービスの有効化"),
    metrics: bool = typer.Option(False, "--metrics", help="メトリクスの有効化"),
    trace: bool = typer.Option(False, "--trace", help="トレースの有効化"),
    workers: int = typer.Option(1, "--workers", "-w", help="ワーカー数"),
    debug: bool = typer.Option(False, "--debug", help="デバッグモードの有効化"),
    color: bool = typer.Option(True, "--color/--no-color", help="カラーログの有効化"),
    log_file: str = typer.Option(None, "--log-file", help="ログファイルのパス"),
) -> None:
    """サーバーを起動する"""
    # ロギングの設定 - カラーサポート追加
    setup_logging(
        log_level=log_level.lower(),
        enable_colors=color,
        log_file=log_file,
    )

    # オプションを設定
    options = {
        "log_level": log_level.lower(),
        "enable_public": public,
        "enable_internal": internal,
        "metrics": metrics,
        "trace": trace,
        "workers": workers,
        "debug": debug,
    }

    if service:
        options["services"] = service

    # サーバーの実行
    asyncio.run(Server.run(config_path=config_file, options=options))


@server_app.command("list")
def list_services(
    log_level: str = typer.Option("info", "--log-level", "-l", help="ログレベル"),
    color: bool = typer.Option(True, "--color/--no-color", help="カラーログの有効化"),
) -> None:
    """登録されているサービスを一覧表示する"""
    # カラーロギングを設定
    setup_logging(log_level=log_level.lower(), enable_colors=color)

    # サービスの自動検出
    discover_services()

    # 登録されたサービスの取得
    services = ServiceRegistry.get_all_services()

    if not services:
        typer.echo("No services registered")
        return

    typer.echo("Registered services:")
    for service_name, service_class in services.items():
        if service_class.get_config():
            deps = (
                ", ".join(service_class.get_config().dependencies)
                if service_class.get_config().dependencies
                else "none"
            )

            # インターフェース情報を取得
            public_interfaces = service_class.get_public_interfaces()
            internal_interfaces = service_class.get_internal_interfaces()
            interface_info = (f"public interfaces: {len(public_interfaces)}, internal interfaces: {len(internal_interfaces)}")

            typer.echo(f"  - {service_name} (dependencies: {deps}) ({interface_info})")
        else:
            typer.echo(f"  - {service_name} [unconfigured]")


if __name__ == "__main__":
    app()
