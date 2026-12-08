import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

# LogUtil 的内部实现，仅用于 setDir()，不对外使用
class _DailyRotatingFileHandler(RotatingFileHandler):
    """按天切换日志文件（log_YYYYMMDD.log），单个文件仍按大小轮转。"""

    def __init__(self, logDir, maxBytes=0, backupCount=0, encoding=None):
        self._logDir = logDir
        self._day = datetime.now().strftime("%Y%m%d")
        super().__init__(
            self._fileOf(self._day),
            maxBytes=maxBytes,
            backupCount=backupCount,
            encoding=encoding,
        )

    def _fileOf(self, day):
        return os.path.join(self._logDir, f"log_{day}.log")

    def _switchDay(self, day):
        # emit 在 handler 锁内被调用，这里不需要额外加锁
        self._day = day
        if self.stream:
            self.stream.close()
            self.stream = None
        self.baseFilename = os.path.abspath(self._fileOf(day))
        self.stream = self._open()

    def emit(self, record):
        today = datetime.now().strftime("%Y%m%d")
        if today != self._day:
            try:
                self._switchDay(today)
            except Exception:
                self.handleError(record)
                return
        super().emit(record)

class LogUtil:
    _logger = None
    _logDir = "logs"  # 默认日志目录
    _maxBytes = 10 * 1024 * 1024  # 最大文件大小：10MB
    _backupCount = 10  # 保留备份文件数量

    @staticmethod
    def setDir(logDir, maxBytes=None, backupCount=None):
        """
        设置日志文件的路径和大小限制
        :param logDir: 日志文件目录
        :param maxBytes: 单个日志文件最大字节数，默认10MB
        :param backupCount: 保留的备份文件数量，默认10个
        """
        LogUtil._logDir = logDir

        if maxBytes is not None:
            LogUtil._maxBytes = maxBytes
        if backupCount is not None:
            LogUtil._backupCount = backupCount

        os.makedirs(logDir, exist_ok=True)

        # 配置日志记录器
        logger = logging.getLogger("FastAPILogger")
        logger.setLevel(logging.DEBUG)

        # 清除之前的处理器，避免重复日志（先摘除再关闭，否则文件句柄会泄漏）
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()

        # 创建按天切换、按大小轮转的文件处理器
        fileHandler = _DailyRotatingFileHandler(
            logDir,
            maxBytes=LogUtil._maxBytes,
            backupCount=LogUtil._backupCount,
            encoding="utf-8"
        )
        fileHandler.setLevel(logging.DEBUG)

        # 创建控制台处理器
        consoleHandler = logging.StreamHandler()
        consoleHandler.setLevel(logging.DEBUG)

        # 定义日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        fileHandler.setFormatter(formatter)
        consoleHandler.setFormatter(formatter)

        # 添加处理器到日志记录器
        logger.addHandler(fileHandler)
        logger.addHandler(consoleHandler)

        LogUtil._logger = logger

    @staticmethod
    def debug(message):
        """
        记录调试信息
        :param message: 调试信息内容
        """
        if LogUtil._logger is None:
            LogUtil._initializeLogger()
        LogUtil._logger.debug(message)

    @staticmethod
    def info(message):
        """
        记录普通信息
        :param message: 普通信息内容
        """
        if LogUtil._logger is None:
            LogUtil._initializeLogger()
        LogUtil._logger.info(message)

    @staticmethod
    def error(message):
        """
        记录错误信息
        :param message: 错误信息内容
        """
        if LogUtil._logger is None:
            LogUtil._initializeLogger()
        LogUtil._logger.error(message)

    @staticmethod
    def fatal(message):
        """
        记录致命错误信息
        :param message: 致命错误信息内容
        """
        if LogUtil._logger is None:
            LogUtil._initializeLogger()
        # 在Python logging中，fatal是error级别的别名
        LogUtil._logger.fatal(message)

    @staticmethod
    def _initializeLogger():
        """
        初始化日志记录器
        """
        # 确保日志目录存在
        os.makedirs(LogUtil._logDir, exist_ok=True)
        LogUtil.setDir(LogUtil._logDir)
