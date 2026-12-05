"""ORM models. Tables arrive milestone by milestone (users and content in W1)."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
