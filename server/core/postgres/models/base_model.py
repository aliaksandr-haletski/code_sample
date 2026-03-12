import datetime
import uuid

import sqlalchemy as sa
from sqlalchemy import UUID

from server.core.postgres.setup_db import Base


class BaseModel(Base):
    __abstract__ = True
    """ Base model class """

    @classmethod
    def pk_name(cls):
        """Pick"""
        return cls.__mapper__.primary_key[0].name

    def as_dict(self) -> dict:
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


class BaseUUIDModel(BaseModel):
    __abstract__ = True
    """ Base uuid model """
    uid = sa.Column(UUID(as_uuid=True), default=uuid.uuid4)


class TimeStampMixin:
    created_at = sa.Column(sa.DateTime, nullable=True, default=datetime.datetime.now)
    updated_on = sa.Column(sa.DateTime, nullable=True, default=datetime.datetime.now, onupdate=datetime.datetime.now)


class BaseTimeStampedModel(TimeStampMixin, BaseModel):
    __abstract__ = True
    """ Base time stamped model """


class BaseTimeStampedUUIDModel(TimeStampMixin, BaseModel):
    __abstract__ = True
    """ Base time stamped uuid model """
    uid = sa.Column(UUID(as_uuid=True), default=uuid.uuid4, index=True)

