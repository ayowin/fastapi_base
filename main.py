import uvicorn
from Lifespan import lifespan
from assembly.ExceptionRegister import ExceptionRegister
from assembly.RouterRegister import RouterRegister
from fastapi_offline import FastAPIOffline
from middleware.LogMiddleware import LogMiddleware

app = FastAPIOffline(lifespan=lifespan)

# 中间件：后添加的在外层，当前只有日志
app.add_middleware(LogMiddleware)

# 统一异常处理器：HTTP 错误、参数校验失败、未处理异常
ExceptionRegister.register(app)

# 按约定自动注册 controller 包下的所有路由（XxxController.py -> /xxx）
RouterRegister.register(app, package="controller")

@app.get("/")
def index():
    content = {"content": "Welcome to access our fastapi service!"}
    return content

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
