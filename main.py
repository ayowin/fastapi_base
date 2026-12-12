import uvicorn
from Lifespan import lifespan
from assembly.AuthRegister import AuthRegister
from assembly.ExceptionRegister import ExceptionRegister
from assembly.RouterRegister import RouterRegister
from fastapi_offline import FastAPIOffline
from middleware.LogMiddleware import LogMiddleware

app = FastAPIOffline(lifespan=lifespan)

# 中间件：日志中间件等
app.add_middleware(LogMiddleware)

# 统一异常处理器：HTTP 错误、参数校验失败、未处理异常
ExceptionRegister.register(app)

# 鉴权校验器：对 @Auth 标记的接口进行鉴权，这行代码放置在注册路由之前
AuthRegister.register(app)

# 路由自动注册：自动注册 controller 包下的所有路由（XxxController.py -> /xxx）
RouterRegister.register(app, package="controller")

@app.get("/")
def index():
    content = {"content": "Welcome to access our fastapi service!"}
    return content

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
