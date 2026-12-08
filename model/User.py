# 由MysqlModelsGeneratorUtil工具类生成，可手动调整

from sqlalchemy import Column, DateTime, Integer, String, func, text
from model.Base import Base


class User(Base):
    """user 表"""

    __tablename__ = "user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False)
    password = Column(String(255), nullable=False)
    createdAt = Column("created_at", DateTime, nullable=False, server_default=text('CURRENT_TIMESTAMP'))
    updatedAt = Column("updated_at", DateTime, nullable=False, server_default=text('CURRENT_TIMESTAMP'), onupdate=func.now())
