from contextlib import asynccontextmanager

from db.MysqlManager import mysqlManager
from db.RedisManager import redisManager

@asynccontextmanager
async def lifespan(app):
    """应用退出时释放 MySQL 与 Redis 的连接池。"""
    yield
    redisManager.close()
    mysqlManager.dispose()
