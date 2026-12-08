"""config.yml 读取工具。"""

from pathlib import Path

import yaml


class ConfigUtil:
    """读取项目根目录的 config.yml，首次读取后缓存。"""

    _configPath = Path(__file__).resolve().parent.parent / "config.yml"
    _config = None

    @staticmethod
    def load():
        """返回完整配置，首次调用时读取文件。"""
        if ConfigUtil._config is None:
            with open(ConfigUtil._configPath, encoding="utf-8") as file:
                ConfigUtil._config = yaml.safe_load(file) or {}
        return ConfigUtil._config

    @staticmethod
    def getSection(name):
        """返回指定配置段，不存在时抛出 KeyError。"""
        return ConfigUtil.load()[name]

    @staticmethod
    def reload():
        """清空缓存并重新读取 config.yml。"""
        ConfigUtil._config = None
        return ConfigUtil.load()
