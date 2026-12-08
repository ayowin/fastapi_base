import json
import uuid
import redis
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import inspect
from sqlalchemy.orm import Session
from config.MysqlConfig import getMysqlSession, mysqlManager
from config.RedisConfig import getRedisConnection
from model.User import User as User
from util.LogUtil import LogUtil

router = APIRouter()

class LoginRequest(BaseModel):
    username: str
    password: str

@router.get("/")
def index():
    return {"message": "user module"}    

@router.get("/{userId:int}")
def getUserById(userId: int, session = Depends(getMysqlSession)):
    # 获取数据库会话（依赖注入的方式）
    user = session.query(User).filter(User.id == userId).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    LogUtil.info(jsonable_encoder(user))
    return user

@router.get("/users")
def getUsers():
    # 获取数据库会话（主动创建的方式）
    session = mysqlManager.getSession()
    try:
        users = session.query(User).all()
        LogUtil.info(jsonable_encoder(users))
        return users
    finally:
        mysqlManager.closeSession(session)

@router.post("/login")
def login(payload: LoginRequest, session: Session = Depends(getMysqlSession), connection: redis.Redis = Depends(getRedisConnection)):
    """校验用户名密码，成功后生成 token 并以 24 小时有效期写入 Redis。"""
    user = session.query(User).filter(User.username == payload.username).first()
    if user is None or user.password != payload.password:
        LogUtil.info(f"登录失败: {payload.username}")
        return JSONResponse(
            status_code=401,
            content={"success": False, "message": "登录失败"},
        )
    # 用户表全部字段序列化后作为登录态存入 Redis
    userData = {attr.key: getattr(user, attr.key) for attr in inspect(User).column_attrs}
    token = uuid.uuid4().hex
    connection.setex(
        token,
        24*60*60,
        json.dumps(userData, ensure_ascii=False, default=str),
    )
    LogUtil.info(f"登录成功: {payload.username}")
    return {"success": True, "message": "登录成功", "token": token}

@router.post("/logout")
def logout(token: str | None = Header(default=None), connection: redis.Redis = Depends(getRedisConnection)):
    """从请求头 token 取登录态并删除，token 不存在时同样按成功应答。"""
    if not token:
        return JSONResponse(
            status_code=401,
            content={"success": False, "message": "缺少 token"},
        )
    connection.delete(token)
    LogUtil.info("退出登录")
    return {"success": True, "message": "退出登录成功"}