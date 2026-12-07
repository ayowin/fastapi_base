import redis

class RedisManager:
    def __init__(self):
        # Redis连接配置
        self.REDIS_HOST = "localhost"
        self.REDIS_PORT = 6379
        self.REDIS_DB = 0
        self.REDIS_PASSWORD = None
        self.REDIS_DECODE_RESPONSES = True

        # 进程内共享一个客户端，ConnectionPool 与 Redis 客户端都是线程安全的
        self.client = redis.Redis(
            host=self.REDIS_HOST,
            port=self.REDIS_PORT,
            db=self.REDIS_DB,
            password=self.REDIS_PASSWORD,
            decode_responses=self.REDIS_DECODE_RESPONSES,
            max_connections=50,          # 单进程连接上限，避免无限建连
            socket_timeout=3,            # 读写超时，Redis 卡住时快速失败
            socket_connect_timeout=3,    # 建连超时
            health_check_interval=30,    # 空闲连接定期探活
            client_name="fastapi_base",  # 便于在 Redis 端 CLIENT LIST 里定位
        )

    def getConnection(self) -> redis.Redis:
        """获取共享客户端（线程安全），调用方不需要关闭"""
        return self.client

    def closeConnection(self, connection=None):
        """兼容旧调用：共享客户端由连接池管理，不在这里销毁"""
        if connection is not None and connection is not self.client:
            connection.close()

    def close(self):
        """应用退出时释放连接池"""
        self.client.close()

# 创建全局RedisManager实例
redisManager = RedisManager()

# 依赖注入
def getRedisConnection():
    yield redisManager.getConnection()
