from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session


class MysqlManager:
    """MySQL 连接管理器。

    只接收连接参数，不读取项目配置，可单独复制到其他项目使用。
    """

    def __init__(
        self,
        host,
        port,
        database,
        user,
        password,
        echo=False,
        poolSize=10,
        maxOverflow=20,
        poolTimeout=30,
        connectTimeout=5,
    ):
        self.DB_HOST = host
        self.DB_PORT = str(port)
        self.DB_NAME = database
        self.DB_USER = user
        self.DB_PASSWORD = password

        self.DATABASE_URL = (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )

        # QueuePool 本身是线程安全的，这里解决的是连接可用性问题
        self.engine = create_engine(
            self.DATABASE_URL,
            echo=echo,
            pool_pre_ping=True,                    # 取连接前探活，避免拿到已断开的连接
            pool_recycle=1800,                     # 30 分钟回收，必须小于 MySQL wait_timeout
            pool_size=poolSize,
            max_overflow=maxOverflow,
            pool_timeout=poolTimeout,
            connect_args={"connect_timeout": connectTimeout},
        )

        # 会话工厂：每个请求取一个新 Session，Session 不跨线程共享
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False)

    def getSession(self) -> Session:
        """获取数据库会话（每个请求/线程独立）"""
        return self.SessionLocal()

    def closeSession(self, session: Session):
        """关闭会话，未提交的事务会被回滚"""
        session.close()

    def dispose(self):
        """释放连接池，应用退出时调用"""
        self.engine.dispose()
