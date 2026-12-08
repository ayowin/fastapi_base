import traceback

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from util.LogUtil import LogUtil


def registerExceptionHandlers(app: FastAPI) -> None:
    """注册统一的错误响应：HTTP 错误、参数校验失败、未处理异常。"""

    @app.exception_handler(StarletteHTTPException)
    async def handleHttpException(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"success": False, "message": exc.detail},
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def handleValidationError(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "请求参数校验失败",
                "detail": jsonable_encoder(exc.errors()),
            },
        )

    @app.exception_handler(Exception)
    async def handleUnexpectedException(request: Request, exc: Exception):
        LogUtil.error(
            f"未处理异常 {request.method} {request.url.path}: {exc}\n{traceback.format_exc()}"
        )
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "服务器内部错误"},
        )
