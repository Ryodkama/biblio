import os
import subprocess
import sys
from pathlib import Path

import typer

"""
既存のテンプレートを活用したAlembicラッパー
このスクリプトは modules/framework/mysql/alembic_wrapper.py に保存します
"""
# Typerアプリの作成
app = typer.Typer(help="Alembicを使用したマイグレーション管理ツール")


def get_migration_path(service_name: str) -> Path:
    """サービスのマイグレーションディレクトリパスを取得"""
    return Path(f"src/services/{service_name}/infrastructure/migration")


def get_template_dir() -> Path:
    """テンプレートディレクトリのパスを取得"""
    return Path(__file__).parent / "alembic_template"


def get_database_url(service_name: str) -> str:
    try:
        # サービス設定から取得を試みる
        import importlib
        module_path = f"src.services.{service_name}.server"
        module = importlib.import_module(module_path)

        # サービスクラスを探す
        for attr_name in dir(module):
            if attr_name.endswith("Service"):
                service_class = getattr(module, attr_name)
                if hasattr(service_class, "get_service_config"):
                    service_config = service_class.get_service_config()
                    if service_config and hasattr(service_config, "database"):
                        db_config = service_config.database
                        return f"mysql+pymysql://{db_config.user}:{db_config.password}@{db_config.host}:{db_config.port}/{db_config.database}"
    except (ImportError, AttributeError) as e:
        typer.echo(f"サービス設定の取得に失敗: {e}")

    # デフォルト値を返す
    return f"mysql+pymysql://root:rootpassword@localhost/{service_name}"


def ensure_migration_dir(service_name: str) -> Path:
    """マイグレーションディレクトリの存在を確認/作成"""
    migration_path = get_migration_path(service_name)
    if not migration_path.exists():
        migration_path.mkdir(parents=True, exist_ok=True)
        typer.echo(f"作成: {migration_path}")
    return migration_path


def ensure_script_py_mako(migration_path: Path) -> None:
    """script.py.makoファイルの存在を確認/作成"""
    script_mako_path = migration_path / "script.py.mako"
    if not script_mako_path.exists():
        script_mako_content = """\"""
Revision script created by Alembic.

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

\"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# revision identifiers, used by Alembic.
revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
"""
        with Path.open(script_mako_path, "w", encoding="utf-8") as f:
            f.write(script_mako_content)
        typer.echo(f"作成: {script_mako_path}")


@app.command()
def init(
    service: str = typer.Argument(..., help="対象サービス名"),
) -> None:
    """マイグレーション環境を初期化します"""
    # マイグレーションディレクトリの作成
    migration_path = ensure_migration_dir(service)

    # テンプレートディレクトリの確認
    template_dir = get_template_dir()
    if not template_dir.exists():
        typer.echo(f"エラー: テンプレートディレクトリが見つかりません: {template_dir}")
        typer.echo("modules/framework/mysql/alembic_template ディレクトリが存在することを確認してください")
        sys.exit(1)

    # alembic.ini.templateの確認
    alembic_ini_template = template_dir / "alembic.ini.template"
    if not alembic_ini_template.exists():
        typer.echo(f"エラー: alembic.ini.templateが見つかりません: {alembic_ini_template}")
        sys.exit(1)

    # env.py.templateの確認
    env_py_template = template_dir / "env.py.template"
    if not env_py_template.exists():
        typer.echo(f"エラー: env.py.templateが見つかりません: {env_py_template}")
        sys.exit(1)

    # versionsディレクトリの作成
    versions_dir = migration_path / "versions"
    if not versions_dir.exists():
        versions_dir.mkdir(parents=True)
        typer.echo(f"作成: {versions_dir}")

    # script.py.makoの作成
    ensure_script_py_mako(migration_path)

    # alembic.iniの作成
    ini_path = migration_path / "alembic.ini"
    if not ini_path.exists():
        with Path.open(alembic_ini_template, encoding="utf-8") as src, Path.open(ini_path, "w", encoding="utf-8") as dst:
            content = src.read()
            # データベースURL設定を置換
            db_url = get_database_url(service)
            content = content.replace("mysql+pymysql://root:password@localhost/mydb", db_url)
            dst.write(content)
        typer.echo(f"作成: {ini_path}")

    # env.pyの作成
    env_py_path = migration_path / "env.py"
    if not env_py_path.exists():
        with Path.open(env_py_template, encoding="utf-8") as src, Path.open(env_py_path, "w", encoding="utf-8") as dst:
            content = src.read()
            # サービス名を置換(もしテンプレート内で{service_name}が使われている場合)
            content = content.replace("{service_name}", service)
            dst.write(content)
        typer.echo(f"作成: {env_py_path}")

    typer.echo(f"サービス {service} のマイグレーション環境が初期化されました")
    typer.echo(f"マイグレーションディレクトリ: {migration_path}")
    typer.echo(f"設定ファイル: {ini_path}")
    typer.echo(f"マイグレーションスクリプトは {versions_dir} に作成されます")


def run_alembic_command(service_name: str, alembic_args: list) -> None:
    """指定されたサービスに対してAlembicコマンドを実行"""
    # service_nameの検証
    if not isinstance(service_name, str) or not service_name.isalnum():
        typer.echo(f"エラー: 不正なサービス名です: {service_name}")
        sys.exit(1)

    # alembic_argsの検証
    if not isinstance(alembic_args, list):
        typer.echo("エラー: alembic_argsはリスト形式である必要があります")
        sys.exit(1)

    # 各引数が文字列であることを確認
    for arg in alembic_args:
        if not isinstance(arg, str):
            typer.echo(f"エラー: 全ての引数は文字列である必要があります: {arg}")
            sys.exit(1)

    migration_path = get_migration_path(service_name)
    ini_path = migration_path / "alembic.ini"

    if not ini_path.exists():
        typer.echo(f"エラー: {service_name} のマイグレーション設定が見つかりません")
        typer.echo(f"先に初期化を実行してください: python -m modules.framework.mysql.migration init {service_name}")
        sys.exit(1)

    # 実行前にディレクトリ構造を確認
    if not (migration_path / "env.py").exists():
        typer.echo("エラー: env.pyファイルが見つかりません")
        typer.echo(f"先に初期化を再実行してください: python -m modules.framework.mysql.migration init {service_name}")
        sys.exit(1)

    # script.py.makoが存在しない場合は作成
    ensure_script_py_mako(migration_path)

    if not (migration_path / "versions").exists():
        versions_dir = migration_path / "versions"
        versions_dir.mkdir(parents=True, exist_ok=True)
        typer.echo(f"versionsディレクトリを作成しました: {versions_dir}")

    # alembic.iniのパスを指定してコマンドを実行
    cmd = ["alembic", "-c", str(ini_path)]
    cmd.extend(alembic_args)

    typer.echo(f"実行: {' '.join(cmd)}")

    try:
        # カレントディレクトリをマイグレーションディレクトリに変更して実行
        current_dir = Path.cwd()
        os.chdir(migration_path)

        # ここでruff noqaディレクティブを追加して、この特定の警告を無視
        subprocess.run(cmd, check=True, shell=False)  # noqa: S603

        os.chdir(current_dir)
    except subprocess.CalledProcessError as e:
        typer.echo(f"エラー: Alembicコマンドの実行に失敗しました: {e}")
        sys.exit(1)


@app.command()
def create(
    service: str = typer.Argument(..., help="対象サービス名"),
    message: str = typer.Option(..., "--message", "-m", help="マイグレーションの説明"),
    autogenerate: bool = typer.Option(False, "--autogenerate", help="モデルからマイグレーションを自動生成"),
) -> None:
    """新しいマイグレーションを作成します"""
    alembic_args = ["revision"]
    if autogenerate:
        alembic_args.append("--autogenerate")
    alembic_args.extend(["-m", message])
    run_alembic_command(service, alembic_args)


@app.command()
def upgrade(
    service: str = typer.Argument(..., help="対象サービス名"),
    revision: str = typer.Option("head", "--revision", "-r", help="適用するリビジョン"),
) -> None:
    """マイグレーションを適用します"""
    run_alembic_command(service, ["upgrade", revision])


@app.command()
def downgrade(
    service: str = typer.Argument(..., help="対象サービス名"),
    revision: str = typer.Option(..., "--revision", "-r", help="ロールバック先のリビジョン"),
) -> None:
    """マイグレーションをロールバックします"""
    run_alembic_command(service, ["downgrade", revision])


@app.command()
def history(
    service: str = typer.Argument(..., help="対象サービス名"),
) -> None:
    """マイグレーション履歴を表示します"""
    run_alembic_command(service, ["history"])


@app.command()
def current(
    service: str = typer.Argument(..., help="対象サービス名"),
) -> None:
    """現在適用されているマイグレーションのリビジョンを表示します"""
    run_alembic_command(service, ["current"])


@app.command()
def direct(
    service: str = typer.Argument(..., help="対象サービス名"),
    args: str = typer.Argument(..., help="Alembicに渡す引数"),
) -> None:
    """Alembicコマンドを直接実行します"""
    run_alembic_command(service, args.split())


if __name__ == "__main__":
    app()
