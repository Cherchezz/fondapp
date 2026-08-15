from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import create_engine

from settings import DB_SQLALCHEMY_URL


class Base(DeclarativeBase):
    pass


_engine = create_engine(DB_SQLALCHEMY_URL, pool_pre_ping=True)
session = sessionmaker(bind=_engine, expire_on_commit=False)
