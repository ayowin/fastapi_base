import traceback

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from util.LogUtil import LogUtil


class ExceptionRegister:
    """统一异常响应：HTTP 错误、参数校验失败、未处理异常。"""

    @staticmethod
    def register(app: FastAPI) -> None:
        """把三个异常处理器注册到应用。"""
        app.add_exception_handler(
            StarletteHTTPException, ExceptionRegister.handleHttpException
        )
        app.add_exception_handler(
            RequestValidationError, ExceptionRegister.handleValidationError
        )
        app.add_exception_handler(Exception, ExceptionRegister.handleUnexpectedException)

    @staticmethod
    async def handleHttpException(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"success": False, "message": exc.detail},
            headers=getattr(exc, "headers", None),
        )

    @staticmethod
    async def handleValidationError(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "success": False,
                "message": "请求参数校验失败",
                "detail": jsonable_encoder(exc.errors()),
            },
        )

    @staticmethod
    async def handleUnexpectedException(
        request: Request, exc: Exception
    ) -> JSONResponse:
        LogUtil.error(
            f"未处理异常 {request.method} {request.url.path}: {exc}\n{traceback.format_exc()}"
        )
        return JSONResponse(
            status_code=500,
            content={"success": False, "message": "服务器内部错误"},
        )
