# データベースのセッションを提供するモジュール
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from modules.framework.mysql.mysql_connector import MySQLConnector

# MySQL接続の初期化
mysql_connector = MySQLConnector()

# MySQLセッションの初期化


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """依存関係としてSQLAlchemyのセッションを提供."""
    await mysql_connector.init_connection()  # 接続の初期化
    db_session = mysql_connector.get_session()  # セッションを取得
    try:
        yield db_session  # セッションを返す
    finally:
        # セッションが閉じられた後に接続のクローズ
        await mysql_connector.close()
