import importlib
import pkgutil
import re

from fastapi import FastAPI
from fastapi.routing import APIRouter

from util.LogUtil import LogUtil


class RouterRegister:
    """按约定自动注册 controller 包下的路由。

    约定：
    1. controller 包下，文件名以 Controller.py 或 _controller.py 结尾的模块才会被扫描；
    2. 模块必须暴露模块级变量 router（fastapi.APIRouter 实例）；
    3. 路由前缀默认由文件名推导：UserController -> /user，AdminUserController -> /admin_user；
    4. 模块可选覆盖：ROUTER_PREFIX（显式前缀）、ROUTER_TAGS（文档分组）、
       ROUTER_ENABLED（置为 False 则跳过该模块）。
    """

    _SUFFIX = re.compile(r"(Controller|_controller)$")

    @staticmethod
    def register(app: FastAPI, package: str = "controller") -> dict[str, str]:
        """扫描 package 并注册全部路由，返回 {前缀: 模块名} 供调试和测试使用。"""
        pkg = importlib.import_module(package)
        registered: dict[str, str] = {}

        for info in sorted(pkgutil.iter_modules(pkg.__path__), key=lambda m: m.name):
            name = info.name
            if name.startswith("_") or not RouterRegister._SUFFIX.search(name):
                continue

            module = importlib.import_module(f"{package}.{name}")
            if getattr(module, "ROUTER_ENABLED", True) is False:
                LogUtil.info(f"[router] 跳过 {package}.{name}（ROUTER_ENABLED=False）")
                continue

            router = getattr(module, "router", None)
            if not isinstance(router, APIRouter):
                raise TypeError(f"{package}.{name} 没有暴露 APIRouter 实例变量 router")

            # 显式声明空前缀也是合法值，因此不能用 or 兜底
            declared = getattr(module, "ROUTER_PREFIX", None)
            prefix = declared if declared is not None else RouterRegister._prefixFromName(name)
            if declared is None and not prefix:
                continue

            if prefix in registered:
                raise ValueError(f"路由前缀冲突: {prefix!r}（{registered[prefix]} 与 {name}）")
            registered[prefix] = name

            tags = getattr(module, "ROUTER_TAGS", None)
            app.include_router(router, prefix=prefix, tags=tags)
            LogUtil.info(f"[router] {name} -> {prefix}")

        return registered

    @staticmethod
    def _prefixFromName(moduleName: str) -> str:
        """UserController -> /user，AdminUserController -> /admin_user。"""
        base = RouterRegister._SUFFIX.sub("", moduleName)
        return f"/{RouterRegister._camelToSnake(base)}" if base else ""

    @staticmethod
    def _camelToSnake(name: str) -> str:
        s = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s).lower()
