from abc import ABC, abstractmethod
from dataclasses import dataclass

import aiomysql
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker


@dataclass
class MySQLConfig:
    """MySQLの接続設定."""

    host: str
    port: int
    user: str
    password: str
    database: str
    minsize: int = 1
    maxsize: int = 10


class AbstractMySQLClient(ABC):
    """MySQL クライアントのインターフェース."""

    @abstractmethod
    async def execute(self, query: str, params: tuple = ()) -> None:
        pass

    @abstractmethod
    async def fetch_one(self, query: str, params: tuple = ()) -> dict:
        pass

    @abstractmethod
    async def fetch_all(self, query: str, params: tuple = ()) -> list:
        pass


class MySQLConnector:
    """非同期MySQL接続クライアント."""

    def __init__(self, config: MySQLConfig) -> None:
        self.host = config.get("host")
        self.port = config.get("port")
        self.user = config.get("user")
        self.password = config.get("password")
        self.database = config.get("database")
        self.minsize = config.get("minsize", 1)
        self.maxsize = config.get("maxsize", 10)
        self.pool = None
        self.single_connection = None

    async def connect_pool(self) -> None:
        """MySQLの接続プールを作成."""
        if self.pool is None:
            self.pool = await aiomysql.create_pool(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                db=self.database,
                minsize=self.minsize,
                maxsize=self.maxsize,
                autocommit=True,
            )

    async def connect(self) -> None:
        """単一のMySQL接続を作成."""
        if self.single_connection is None:
            self.single_connection = await aiomysql.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                db=self.database,
                autocommit=True,
            )

    async def disconnect_pool(self) -> None:
        """接続プールを閉じる."""
        if self.pool:
            self.pool.close()
            await self.pool.wait_closed()
            self.pool = None

    async def disconnect(self) -> None:
        """単一接続を閉じる."""
        if self.single_connection:
            self.single_connection.close()
            self.single_connection = None

    async def get_pool_connection(self) -> aiomysql.Connection:
        """プールからコネクションを取得."""
        if self.pool is None:
            await self.connect()
        return await self.pool.acquire()

    async def get_connection(self) -> aiomysql.Connection:
        """単一接続を取得."""
        if self.single_connection is None:
            await self.connect_single()
        return self.single_connection

    def get_dabase_url(self) -> str:
        return f"mysql+aiomysql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"

    async def init_connection(self) -> None:
        """接続プールとSQLAlchemyセッションの初期化."""
        # MySQL接続URLの作成
        database_url = self.get_dabase_url()

        # 非同期エンジンの作成
        self.engine = create_async_engine(database_url, echo=True)

        # セッションの設定
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    def get_session(self) -> AsyncSession:
        """セッションの取得."""
        return self.SessionLocal()

    async def close(self) -> None:
        """接続のクローズ."""
        if self.engine:
            await self.engine.dispose()  # エンジンをクローズ

class MySQLQueryExecutor(AbstractMySQLClient):
    """クエリ実行を管理するクラス."""

    def __init__(self, connector: MySQLConnector, *, use_single_connection: bool = False) -> None:
        self.connector = connector
        self.use_single_connection = use_single_connection

    async def get_connection(self) -> aiomysql.Connection:
        """使用する接続タイプを決定."""
        if self.use_single_connection:
            return await self.connector.get_connection()
        return await self.connector.get_pool_connection()

    async def execute(self, query: str, params: tuple = ()) -> None:
        """データを変更するクエリ (INSERT, UPDATE, DELETE)."""
        conn = await self.get_connection()
        async with conn.cursor() as cursor:
            await cursor.execute(query, params)
            await conn.commit()
        if not self.use_single_connection:
            conn.close()

    async def fetch_one(self, query: str, params: tuple = ()) -> dict:
        """1件のデータを取得するクエリ."""
        conn = await self.get_connection()
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            await cursor.execute(query, params)
            result = await cursor.fetchone()
        if not self.use_single_connection:
            conn.close()
        return result

    async def fetch_all(self, query: str, params: tuple = ()) -> list:
        """複数のデータを取得するクエリ."""
        conn = await self.get_connection()
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            await cursor.execute(query, params)
            result = await cursor.fetchall()
        if not self.use_single_connection:
            conn.close()
        return result



# SQLAlchemyの基底クラス
Base = declarative_base()

class MySQLSessionManager:
    """MySQL接続管理とSQLAlchemyセッションの作成."""

    def __init__(self, connector: MySQLConnector) -> None:
        self.connector = connector
        self.engine = None
        self.SessionLocal = None

    async def init_session(self) -> None:
        """接続からSQLAlchemyのエンジンとセッションを作成."""
        connection = await self.connector.get_pool_connection()  # MySQLConnectorからプール接続を取得
        database_url = self.connector.getDabaseURL()
        self.engine = create_async_engine(
            database_url,
            connect_args={"pool": connection},
            echo=True,
        )

        # セッションの設定
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    def get_session(self) -> AsyncSession | None:
        """セッションの取得."""
        if self.SessionLocal:
            return self.SessionLocal()
        return None

    async def close(self) -> None:
        """セッションのクローズ."""
        if self.engine:
            await self.engine.dispose()  # エンジンをクローズ
