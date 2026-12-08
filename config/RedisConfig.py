"""Redis 配置：读取 config.yml 的 redis 段，创建管理器与连接依赖。"""

from db.RedisManager import RedisManager
from util.ConfigUtil import ConfigUtil

settings = ConfigUtil.getSection("redis")

redisManager = RedisManager(
    host=settings["host"],
    port=settings["port"],
    db=settings["db"],
    password=settings["password"],
    clientName=settings.get("clientName"),
)


def getRedisConnection():
    yield redisManager.getConnection()
