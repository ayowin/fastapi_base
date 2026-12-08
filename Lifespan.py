from contextlib import asynccontextmanager

from config.MysqlConfig import mysqlManager
from config.RedisConfig import redisManager

@asynccontextmanager
async def lifespan(app):
    """应用退出时释放 MySQL 与 Redis 的连接池。"""
    yield
    redisManager.close()
    mysqlManager.dispose()
