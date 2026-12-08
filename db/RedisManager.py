import redis


class RedisManager:
    """Redis 连接管理器。

    只接收连接参数，不读取项目配置，可单独复制到其他项目使用。
    """

    def __init__(
        self,
        host,
        port,
        db=0,
        password=None,
        decodeResponses=True,
        maxConnections=50,
        socketTimeout=3,
        socketConnectTimeout=3,
        healthCheckInterval=30,
        clientName=None,
    ):
        self.REDIS_HOST = host
        self.REDIS_PORT = port
        self.REDIS_DB = db
        self.REDIS_PASSWORD = password
        self.REDIS_DECODE_RESPONSES = decodeResponses

        # 进程内共享一个客户端，ConnectionPool 与 Redis 客户端都是线程安全的
        self.client = redis.Redis(
            host=host,
            port=port,
            db=db,
            password=password,
            decode_responses=decodeResponses,
            max_connections=maxConnections,
            socket_timeout=socketTimeout,
            socket_connect_timeout=socketConnectTimeout,
            health_check_interval=healthCheckInterval,
            client_name=clientName,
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
