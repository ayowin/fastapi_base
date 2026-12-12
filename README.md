# FastAPI Base 后端框架

这是一个基于 FastAPI 构建的基础后端框架，集成了 MySQL、Redis 和统一日志，并提供约定式路由注册、`@Auth` 接口鉴权与登录/退出示例，用作后端项目的起步骨架。

## 项目结构

```
fastapi_base/
├── controller/             # 控制器层，处理 HTTP 请求
│   ├── TestController.py     # 测试模块控制器（Redis 示例）
│   └── UserController.py     # 用户模块控制器（含登录/退出）
├── assembly/               # 应用装配器，把能力装配到 app 上
│   ├── AuthRegister.py       # @Auth 标记与登录校验
│   ├── ExceptionRegister.py  # 统一异常处理器注册
│   └── RouterRegister.py     # 约定式路由注册
├── config/                 # 配置模块，一个配置项一个文件
│   ├── MysqlConfig.py        # MySQL 配置、管理器与会话依赖
│   └── RedisConfig.py        # Redis 配置、管理器与连接依赖
├── db/                     # 数据库管理模块
│   ├── MysqlManager.py       # MySQL 引擎、连接池（只接收参数）
│   └── RedisManager.py       # Redis 共享客户端（只接收参数）
├── middleware/             # 中间件模块
│   └── LogMiddleware.py      # 请求/响应日志中间件
├── model/                  # 数据模型层
│   ├── Base.py               # 模型基类
│   └── User.py               # 用户表模型
├── util/                   # 工具类模块
│   ├── ConfigUtil.py         # config.yml 读取工具
│   ├── LogUtil.py            # 日志工具（按天 + 按大小轮转）
│   └── MysqlModelsGeneratorUtil.py  # 根据表结构生成模型
├── tests/
│   ├── LoginLogoutTest.py    # 登录/退出的命令行验证工具
│   └── MysqlModelsGeneratorTest.py  # 模型生成器端到端测试
├── Lifespan.py             # 应用退出钩子，释放连接池
├── Clean.py                # 项目清理脚本
├── config.yml              # MySQL / Redis 连接配置
├── fastapi_base.sql        # MySQL 数据库初始化脚本
├── main.py                 # 应用入口文件
├── requirements.txt        # 依赖版本清单
├── .gitignore
└── README.md               # 项目说明文档
```

## 功能特性

- **基于 FastAPI**：现代化、高性能的 Python Web 框架
- **离线 Swagger UI**：使用 `fastapi-offline` 提供离线 API 文档
- **MySQL 支持**：SQLAlchemy 连接池（取连接探活、定时回收、建连超时），通过依赖注入提供会话
- **Redis 支持**：进程内共享客户端（连接上限、读写超时、空闲探活），线程安全
- **路由自动注册**：`controller/` 下按文件名约定自动注册，`main.py` 无需逐个 `include_router`
- **登录示例**：MySQL 校验账号密码，UUID 生成 token，Redis 保存 24 小时会话，`@Auth` 标记需要登录的接口
- **日志管理**：统一 `LogUtil`，按天切换文件、单文件按大小轮转，同时输出到控制台
- **日志中间件**：自动记录客户端地址、请求方法、URL、响应状态码与处理时间
- **统一错误响应**：HTTP 错误、参数校验失败与未处理异常都返回 `{"success": false, "message": ...}` 结构
- **模型生成器**：按 MySQL 表结构生成 `model/` 下的模型文件，覆盖 MySQL 常用类型（含 BLOB 变体、ENUM、SET 等）
- **辅助脚本**：`Clean.py` 清理缓存与日志；`tests/LoginLogoutTest.py` 替代 Postman 做登录验证

## 技术栈

- **Python**: 3.10+
- **FastAPI**: Web 框架
- **SQLAlchemy**: ORM 框架（2.x）
- **MySQL**: 关系型数据库
- **PyMySQL**: MySQL 连接驱动
- **Redis**: 缓存数据库
- **FastAPI-Offline**: 离线 API 文档
- **PyYAML**: 解析 `config.yml`
- **httpx**: `tests/LoginLogoutTest.py` 发送 HTTP 请求

## 安装与运行

### 1. 环境准备

确保已安装 Python 3.10+，然后在项目根目录安装锁定版本的依赖：

```bash
pip install -r requirements.txt
```

### 2. 数据库配置

连接参数统一放在项目根目录的 `config.yml`：

```yaml
mysql:
  host: localhost
  port: 3306
  database: fastapi_base
  user: root
  password: "123456"
  echo: true

redis:
  host: localhost
  port: 6379
  db: 0
  password: null
  clientName: fastapi_base
```

- `mysql.echo` 控制是否打印 SQL：开发环境可保持 `true`，生产环境建议改成 `false`
- `util/ConfigUtil.py` 负责读取并缓存 `config.yml`；`config/MysqlConfig.py`、`config/RedisConfig.py` 分别取对应段落，创建 `mysqlManager`、`redisManager` 以及 `getMysqlSession`、`getRedisConnection` 依赖，业务代码从这两个模块导入即可
- 以后新增配置项时，在 `config/` 下按同样方式新增一个模块，并在 `config.yml` 中增加对应段落
- `db/MysqlManager.py` 与 `db/RedisManager.py` 只接收参数、不读取配置文件，可单独移植到其他项目
- 连接池参数（`poolSize`、`maxOverflow`、`poolTimeout`、`connectTimeout`）和 Redis 客户端参数（`maxConnections`、`socketTimeout` 等）保留在 Manager 构造函数默认值中，需要调整时在 `config/MysqlConfig.py` 或 `config/RedisConfig.py` 实例化处传入

### 3. 初始化数据库

执行 `fastapi_base.sql` 脚本，会创建 `fastapi_base` 数据库、`user` 表，并写入示例账号 `root / 123456`。

```bash
# cmd
mysql -u root -p < fastapi_base.sql

# PowerShell 不支持 < 重定向，改用管道
Get-Content fastapi_base.sql -Raw | mysql -u root -p
```

同时也推荐用 Navicat、SQLyog、DBeaver 等图形工具直接执行该脚本。

脚本创建的表使用 **InnoDB** 引擎与 **utf8mb4** 字符集：支持事务与回滚，并带有 `created_at` / `updated_at` 时间戳。

> **<span style="color:red">InnoDB 与 utf8mb4 的作用</span>**
>
> - **InnoDB**：MySQL 的事务型存储引擎。提供 ACID 事务，`COMMIT` / `ROLLBACK` 真正生效，多条写操作要么全部成功、要么全部回滚；使用行级锁与 MVCC，并发读写时冲突小；具备崩溃恢复能力，异常重启后能自动修复；支持外键，保证关联数据一致。
> - **utf8mb4**：完整的 UTF-8 实现，每个字符最多 4 字节，覆盖全部 Unicode 字符，包括 emoji、生僻字和部分少数民族文字。库、表、列与连接统一使用它，才能保证各类字符存取不乱码；MySQL 8.0 也把它作为默认字符集。

### 4. 启动应用

方式一：直接运行 Python 文件（固定监听 `0.0.0.0:8000`，不支持热重载）

```bash
python main.py
```

方式二：使用 uvicorn 命令（推荐用于开发）

```bash
uvicorn main:app --reload
```

方式三：指定主机和端口

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

启动后可访问 `http://127.0.0.1:8000`。启动日志中会打印自动注册的路由：

```
[router] TestController -> /test
[router] UserController -> /user
```

> **注意**：`--reload` 启用热重载，适合开发阶段；生产环境应省略。`python main.py` 传入的是 app 对象，修改代码后需要手动重启。

## API 接口

### 文档访问

- `http://127.0.0.1:8000/docs`：Swagger UI 交互式文档
- `http://127.0.0.1:8000/redoc`：ReDoc 文档

### 根路径

- `GET /`：返回欢迎信息

### 用户模块（User Module）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/user/` | 返回用户模块信息 |
| GET | `/user/{userId}` | 根据 ID 获取用户；ID 非数字直接 404 |
| GET | `/user/users` | 获取全部用户列表 |
| POST | `/user/login` | 登录，成功返回 token |
| POST | `/user/logout` | 退出登录（`@Auth`），删除 Redis 中的登录态 |

#### 登录 `POST /user/login`

请求体：

```json
{"username": "root", "password": "123456"}
```

成功（HTTP 200）：

```json
{"success": true, "message": "登录成功", "token": "8f3c1d2a9b7e4f60a1c5d8e2b4f7a9c0"}
```

失败（HTTP 401）：

```json
{"success": false, "message": "登录失败"}
```

处理流程：

1. 按 `username` 查询 MySQL，比对 `password`（示例为明文比对）；
2. 生成 `uuid4().hex` 作为 token（32 位十六进制）；
3. 把用户表全部字段序列化为 JSON，以 token 为 key 写入 Redis，有效期 24 小时（`SETEX 86400`）；
4. 返回 token。

#### 退出登录 `POST /user/logout`

请求头带上登录返回的 token：

```
token: 8f3c1d2a9b7e4f60a1c5d8e2b4f7a9c0
```

- token 有效：删除 Redis 键，`HTTP 200 {"success": true, "message": "root 用户已退出登录"}`
- token 缺失、无效或已退出：`HTTP 401 {"success": false, "message": "当前无登录"}`

### 测试模块（Test Module）

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/test/` | 返回测试模块信息 |
| GET | `/test/set` | 在 Redis 中写入测试键值对 |
| GET | `/test/get` | 从 Redis 读取测试键值对 |
| GET | `/test/delete` | 从 Redis 删除测试键值对 |

## 路由自动注册

路由注册在 `main.py` 中只有一行调用：

```python
RouterRegister.register(app, package="controller")
```

扫描 `controller` 包时按以下约定注册：

1. 文件名以 `Controller.py` 或 `_controller.py` 结尾的模块才会被扫描；
2. 模块必须暴露模块级变量 `router`（`APIRouter` 实例）；
3. 前缀由文件名推导：`UserController` 对应 `/user`，`AdminUserController` 对应 `/admin_user`。

新增一个模块只需创建文件，`main.py` 不用改：

```python
# controller/OrderController.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
def index():
    return {"message": "order module"}
```

## 接口鉴权

需要登录的接口用 `@Auth` 标记，不需要的接口不加：

```python
from assembly.AuthRegister import Auth

@router.post("/logout")
@Auth
def logout(...):
    ...
```

`main.py` 中在注册路由之前调用：

```python
AuthRegister.register(app)
```

`AuthRegister` 会把登录校验挂到应用上：带 `@Auth` 的接口从请求头读取 token 并查 Redis，不存在时返回 `HTTP 401 {"success": false, "message": "当前无登录"}`；不带标记的接口直接放行。校验通过后，用户信息放在 `request.state.user`，token 放在 `request.state.token`，接口可以直接使用。

## 代码示例

### MySQL 数据库操作

```python
# 依赖注入：请求结束自动关闭会话，异常时自动回滚
@router.get("/{userId:int}")
def getUserById(userId: int, session=Depends(getMysqlSession)):
    user = session.query(User).filter(User.id == userId).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# 主动创建：需要自己保证关闭
@router.get("/users")
def getUsers():
    session = mysqlManager.getSession()
    try:
        users = session.query(User).all()
        return users
    finally:
        mysqlManager.closeSession(session)
```

### Redis 数据库操作

以下示例来自 `controller/TestController.py`：

```python
# 依赖注入：拿到的是进程内共享客户端，请求结束不需要关闭
@router.get("/set")
def set(connection=Depends(getRedisConnection)):
    result = connection.set("test", "test")
    return result

# 主动获取：同样返回共享客户端，不需要关闭
@router.get("/get")
def get():
    connection = redisManager.getConnection()
    result = connection.get("test")
    return result
```

`redisManager.closeConnection()` 保留用于兼容旧代码：传入非共享客户端时才会真正关闭，共享客户端由连接池统一管理，因此请求里不需要再调用它。

### 登录实现要点

```python
user = session.query(User).filter(User.username == payload.username).first()
if user is None or user.password != payload.password:
    return JSONResponse(status_code=401, content={"success": False, "message": "登录失败"})

# 用户表全部字段序列化，表结构变化时这里无需修改
userData = {attr.key: getattr(user, attr.key) for attr in inspect(User).column_attrs}
token = uuid.uuid4().hex
connection.setex(token, 24 * 60 * 60, json.dumps(userData, ensure_ascii=False, default=str))
```

### 日志工具类使用

日志工具类 `LogUtil` 位于 `util/LogUtil.py`，支持多种日志级别和自定义日志目录。

```python
from util.LogUtil import LogUtil

# 使用默认日志目录 "logs"（相对启动时的工作目录）
LogUtil.info("这是一条信息日志")
LogUtil.debug("这是一条调试日志")
LogUtil.error("这是一条错误日志")
LogUtil.fatal("这是一条致命错误日志")

# 自定义目录与轮转参数
LogUtil.setDir("./my_logs", maxBytes=10 * 1024 * 1024, backupCount=10)
```

日志文件名为 `log_YYYYMMDD.log`，并有以下行为：

- 进程运行跨过零点时，下一条日志自动切换到新日期的文件；
- 单个文件超过 10MB 后按 `log_YYYYMMDD.log.1`、`.2` 轮转，保留 10 个备份；
- 同时输出到控制台；
- 重复调用 `setDir()` 会关闭旧的文件句柄，不会泄漏。

> 多进程部署（`uvicorn --workers N`）时，多个进程会同时写同一文件并争抢轮转，标准库的轮转处理器不支持这种场景；需要多进程时建议改用 `concurrent-log-handler` 或只输出到 stdout。

### 日志中间件

日志中间件 `LogMiddleware` 位于 `middleware/LogMiddleware.py`，已在 `main.py` 中注册，无需额外配置。它会记录：

- 收到请求时的客户端地址、请求方法、完整 URL；
- 请求头（DEBUG 级别）；
- 响应状态码与处理时间；
- 处理异常时的错误信息。

## 测试工具

`tests/LoginLogoutTest.py` 是一个命令行工具，用于替代 Postman 做登录/退出的手动验证，需要服务已启动。

```bash
# 登录，最后一行输出 token
python tests/LoginLogoutTest.py --login

# 用指定 token 退出登录
python tests/LoginLogoutTest.py --logout <token>

# 指定账号
python tests/LoginLogoutTest.py --login -u root -p 123456

# 指定服务地址（--login 与 --logout 通用，可指向远程服务）
python tests/LoginLogoutTest.py --login --base-url http://127.0.0.1:8000
python tests/LoginLogoutTest.py --logout <token> --base-url http://127.0.0.1:8000
```

`--base-url` 对 `--login` 和 `--logout` 都生效；退出登录用的 token 必须来自同一个服务，因为登录态存在该服务的 Redis 里。

`tests/MysqlModelsGeneratorTest.py` 用于验证模型生成器：会临时建库、生成模型、执行增删改查与约束检查，跑完自动清理。

```bash
python tests/MysqlModelsGeneratorTest.py
```

## 项目优势

1. **模块化设计**：控制器、装配器、配置、数据库管理器、模型、工具类、中间件分离
2. **约定优于配置**：新增 controller 无需修改入口文件
3. **连接可复用**：MySQL 连接池、Redis 共享客户端，避免每请求建连
4. **访问方式灵活**：MySQL 会话与 Redis 客户端都支持依赖注入和主动获取两种用法
5. **日志开箱即用**：按天切分、按大小轮转，兼顾可读性与磁盘占用
6. **自带验证工具**：命令行完成登录/退出，无需额外接口测试软件

## 清理脚本

```bash
python Clean.py
```

脚本会删除项目中所有 `__pycache__` 目录以及根目录下的 `logs` 目录，帮助保持目录整洁。

## 注意事项

- 修改数据库连接参数后，请确认 MySQL、Redis 服务正在运行
- 生产环境部署前请修改 `config.yml` 中的数据库用户名和密码，并把 `mysql.echo` 改为 `false`
- 示例账号 `root / 123456` 和登录逻辑均为演示用途，密码为明文存储与比对，正式项目应改为哈希校验
- 登录态保存在 Redis 中；需要登录的接口用 `@Auth` 标记，由 `AuthRegister` 统一校验 token，未标记的接口直接放行
- token 有效期为 24 小时，过期后 Redis 键自动失效，用户需要重新登录
- 日志目录 `logs` 是相对路径，建议从项目根目录启动，否则日志会写到启动目录下
- 单进程部署时日志轮转是安全的；多进程部署需另选日志方案
- `model/xxx.py` 与MySQL数据表的字段必须同步修改，避免模型与表结构不一致
- 应用退出时由 `Lifespan.py` 自动调用 `redisManager.close()` 与 `mysqlManager.dispose()` 释放连接池，无需手动处理
- 定期运行 `Clean.py` 清理缓存与日志
