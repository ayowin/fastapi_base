import uvicorn
from lifespan import lifespan
from util.RouterUtil import RouterUtil
from fastapi_offline import FastAPIOffline
from middleware.LogMiddleware import LogMiddleware

app = FastAPIOffline(lifespan=lifespan)

# 添加日志中间件（过滤器）
app.add_middleware(LogMiddleware)

# 按约定自动注册 controller 包下的所有路由（XxxController.py -> /xxx）
RouterUtil.auto_register(app, package="controller")

@app.get("/")
def index():
    content = {"content": "Welcome to access our fastapi service!"}
    return content

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
