from sqlalchemy import Column, DateTime, Integer, String, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    """用户表模型。

    字段与 fastapi_base.sql 中的 user 表保持一致，
    修改表结构时请同步修改这里，反之亦然。
    """

    __tablename__ = "user"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), nullable=False)
    password = Column(String(255), nullable=False)
    createdAt = Column("created_at", DateTime, nullable=False, server_default=func.now())
    updatedAt = Column("updated_at", DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
