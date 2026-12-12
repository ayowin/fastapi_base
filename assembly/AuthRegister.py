import json

import redis
from fastapi import Depends, FastAPI, Header, HTTPException, Request

from config.RedisConfig import getRedisConnection


def Auth(func):
    """标记接口需要登录。"""
    func.__authRequired__ = True
    return func


class AuthRegister:
    """按 @Auth 标记对接口做登录校验。"""

    @staticmethod
    def register(app: FastAPI) -> None:
        """把登录校验挂到应用上，必须在注册路由之前调用。"""
        app.router.dependencies.append(Depends(AuthRegister.authGuard))

    @staticmethod
    def authGuard(
        request: Request,
        token: str | None = Header(default=None),
        connection: redis.Redis = Depends(getRedisConnection),
    ) -> None:
        """只校验带 @Auth 标记的接口，其余接口直接放行。"""
        route = request.scope.get("route")
        endpoint = getattr(route, "endpoint", None)
        if not getattr(endpoint, "__authRequired__", False):
            return

        if not token:
            raise HTTPException(status_code=401, detail="当前无登录")

        userData = connection.get(token)
        if not userData:
            raise HTTPException(status_code=401, detail="当前无登录")

        request.state.user = json.loads(userData)
        request.state.token = token
