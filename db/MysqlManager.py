from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

class MysqlManager:
    def __init__(self):
        # 数据库连接配置
        self.DB_HOST = "localhost"
        self.DB_PORT = "3306"
        self.DB_NAME = "fastapi_base"
        self.DB_USER = "root"
        self.DB_PASSWORD = "123456"

        self.DATABASE_URL = f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"

        # QueuePool 本身是线程安全的，这里解决的是连接可用性问题
        self.engine = create_engine(
            self.DATABASE_URL,
            echo=True,                            # 打印每条SQL，建议开发环境为True、生产环境为False
            pool_pre_ping=True,                    # 取连接前探活，避免拿到已断开的连接
            pool_recycle=1800,                     # 30 分钟回收，必须小于 MySQL wait_timeout
            pool_size=10,                          # 常驻连接数
            max_overflow=20,                       # 峰值额外连接数
            pool_timeout=30,                       # 池满时最多等待秒数
            connect_args={"connect_timeout": 5},   # 建连超时，避免线程被长时间占住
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

# 创建全局MysqlManager实例
mysqlManager = MysqlManager()

# 依赖注入
def getMysqlSession():
    session = mysqlManager.getSession()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
