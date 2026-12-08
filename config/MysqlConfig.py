"""MySQL 配置：读取 config.yml 的 mysql 段，创建管理器与会话依赖。"""

from db.MysqlManager import MysqlManager
from util.ConfigUtil import ConfigUtil

settings = ConfigUtil.getSection("mysql")

mysqlManager = MysqlManager(
    host=settings["host"],
    port=settings["port"],
    database=settings["database"],
    user=settings["user"],
    password=settings["password"],
    echo=settings["echo"],
)


def getMysqlSession():
    session = mysqlManager.getSession()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
