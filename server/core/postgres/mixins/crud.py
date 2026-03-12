from typing import List, TypeVar, Union

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, desc, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import expression
from sqlalchemy.sql.functions import count

from server.core.enums.status_enum import StatusEnum
from server.core.postgres.setup_db import Base

TableType = TypeVar("TableType", bound=Base)
CreateBaseSchema = TypeVar("CreateBaseSchema", bound=BaseModel)
UpdateBaseSchema = TypeVar("UpdateBaseSchema", bound=BaseModel)


class CRUDMixin:
    table: TableType = None  # type: ignore
    create_scheme: CreateBaseSchema = None  # type: ignore
    update_scheme: UpdateBaseSchema = None  # type: ignore

    @classmethod
    async def _execute_commit(cls, query: expression, session: AsyncSession):
        await session.execute(query)
        await session.commit()

    @classmethod
    async def create(
        cls,
        input_data: create_scheme,
        session: AsyncSession,
        http_exc_text: str = "Record with some unique data exists",
    ):
        """Create model"""
        try:
            obj = cls.table(**input_data.model_dump())
            session.add(obj)
            await session.commit()
        except IntegrityError:
            raise HTTPException(detail=http_exc_text, status_code=400)
        await session.refresh(obj)
        return obj

    @classmethod
    def get_pk_attr(cls):
        """Get PK attribute of table"""
        return getattr(cls.table.__table__.c, cls.table.pk_name())

    @classmethod
    def _check_object(cls, obj: table) -> Union[bool, HTTPException]:
        """Check if object exist"""
        if not obj:
            raise HTTPException(status_code=400, detail="Object does not exist in the database")
        return True

    @classmethod
    async def list(cls, session: AsyncSession) -> table:
        """Get list of filtered objects"""
        query = select(cls.table).order_by(cls.table.id)
        objects = await session.execute(query)
        return objects.scalars().all()

    @classmethod
    async def paginated_list(cls, session: AsyncSession, skip, limit) -> table:
        """Get list of filtered objects with pagination"""
        query = select(cls.table).order_by(cls.table.id).offset(skip).limit(limit)
        objects = await session.execute(query)
        return objects.scalars().all()

    @classmethod
    async def retrieve(
        cls, pk: int, session: AsyncSession, raise_exception: bool = True
    ) -> Union[table, HTTPException]:
        """Get object by primary key"""
        query = select(cls.table).where(cls.get_pk_attr() == pk)
        res = await session.execute(query)
        obj = res.scalars().first()
        if raise_exception:
            cls._check_object(obj)
            await session.refresh(obj)
        return obj

    @classmethod
    async def bulk_retrieve(
        cls, pks: List[int], session: AsyncSession
    ) -> List[table] or HTTPException:
        """Get object by primary key"""
        query = select(cls.table).where(cls.get_pk_attr().in_(pks))
        res = await session.execute(query)
        objs = res.scalars().all()
        [cls._check_object(obj) for obj in objs]
        [await session.refresh(obj) for obj in objs]
        return objs

    @classmethod
    async def update(
        cls,
        pk: int,
        input_data: update_scheme,
        session: AsyncSession,
        partial: bool = False,
        http_exc_text: str = "Record with some unique data exists",
        exclude: set = {},
        raise_exception: bool = False,
    ) -> Union[table, HTTPException]:
        """Update object by specified primary key"""
        input_data_dict = input_data.dict(exclude_unset=partial, exclude=exclude)
        retrieved_obj = await cls.retrieve(pk, session)
        if input_data_dict:
            try:
                query = (
                    update(cls.table)
                    .where(cls.get_pk_attr() == pk)
                    .values(**input_data.dict(exclude_unset=partial, exclude=exclude))
                )
                await cls._execute_commit(query, session)
            except IntegrityError:
                raise HTTPException(status_code=400, detail=http_exc_text)
        if raise_exception:
            raise HTTPException(detail="Empty json", status_code=400)
        return retrieved_obj

    @classmethod
    async def bulk_update(
        cls,
        pks: List[int],
        input_data: update_scheme,
        session: AsyncSession,
        partial: bool = False,
    ) -> List[table] or HTTPException:
        """Update object by specified primary key"""
        retrieved_objs = await cls.bulk_retrieve(pks, session)
        query = (
            update(cls.table)
            .where(cls.get_pk_attr().in_(pks))
            .values(**input_data.dict(exclude_unset=partial))
        )
        await cls._execute_commit(query, session)
        return retrieved_objs

    @classmethod
    async def delete(cls, pk: int, session: AsyncSession) -> dict or HTTPException:
        """Delete object by specified primary key"""
        await cls.retrieve(pk, session)
        query = delete(cls.table).where(cls.get_pk_attr() == pk)
        await cls._execute_commit(query, session)
        return {"status": StatusEnum.success.value}

    @classmethod
    async def delete_by_object(
        cls, object_: table, session: AsyncSession
    ) -> dict or HTTPException:
        """Delete object by specified primary key"""
        query = delete(cls.table).where(cls.get_pk_attr() == object_.id)
        await cls._execute_commit(query, session)
        return {"status": StatusEnum.success.value}

    @classmethod
    async def delete_all(cls, session: AsyncSession):
        query = delete(cls.table)
        await cls._execute_commit(query, session)
        return {"status": StatusEnum.success.value}

    @classmethod
    async def delete_by_ids(cls, session: AsyncSession, ids: List[int]):
        query = delete(cls.table).filter(cls.table.id.in_(ids))
        await cls._execute_commit(query, session)
        return {"status": StatusEnum.success.value}

    @classmethod
    async def delete_by_filter(cls, session: AsyncSession, filters: dict):
        query = delete(cls.table).filter_by(**filters)
        await cls._execute_commit(query, session)
        return {"status": StatusEnum.success.value}

    @classmethod
    async def get_first_by_filter(cls, filters: dict, session: AsyncSession):
        query = select(cls.table).filter_by(**filters)
        res = await session.execute(query)
        return res.scalars().first()

    @classmethod
    async def get_first_by_filter_or_exception(
        cls, filters: dict, session: AsyncSession
    ):
        query = select(cls.table).filter_by(**filters)
        res = await session.execute(query)
        first_object = res.scalars().first()
        cls._check_object(first_object)
        return first_object

    @classmethod
    async def get_first(cls, session: AsyncSession):
        query = select(cls.table)
        res = await session.execute(query)
        return res.scalars().first()

    @classmethod
    async def get_checked_first(cls, session: AsyncSession):
        query = select(cls.table)
        res = await session.execute(query)
        obj = res.scalars().first()
        cls._check_object(obj)
        return obj

    @classmethod
    async def get_checked_first_by_filter(cls, filters: dict, session: AsyncSession):
        obj = await cls.get_first_by_filter(filters=filters, session=session)
        cls._check_object(obj)
        return obj

    @classmethod
    async def get_all_by_filter(cls, filters: dict, session: AsyncSession):
        query = select(cls.table).filter_by(**filters)
        res = await session.execute(query)
        return res.scalars().all()

    @classmethod
    async def get_count_by_filter(cls, filters: dict, session: AsyncSession):
        query = select([count()]).select_from(cls.table).filter_by(**filters)
        res = await session.execute(query)
        return res.scalars().all()[0]

    @classmethod
    async def get_last_by_filter(cls, filters: dict, session: AsyncSession):
        query = select(cls.table).filter_by(**filters).order_by(desc("id"))
        res = await session.execute(query)
        return res.scalars().first()

    @classmethod
    async def get_or_create(cls, input_data: create_scheme, session: AsyncSession):
        res = await cls.get_first_by_filter(input_data.model_dump(), session)
        if res:
            return res
        return await cls.create(input_data, session)

    @classmethod
    async def get_by_ids(cls, ids: [int], session: AsyncSession):
        query = select([cls.table], cls.table.id.in_(ids))
        res = await session.execute(query)
        return res.scalars().unique().all()

    @classmethod
    async def update_with_dict(
        cls,
        pk: int,
        input_data: dict,
        session: AsyncSession,
    ) -> Union[table, HTTPException]:
        """Update object by specified primary key"""
        retrieved_obj = await cls.retrieve(pk, session)
        query = update(cls.table).where(cls.get_pk_attr() == pk).values(**input_data)
        await cls._execute_commit(query, session)
        return retrieved_obj

    @classmethod
    async def bulk_insert(
        cls,
        create_data_list: List[dict],
        session: AsyncSession,
    ):
        try:
            query_insert = insert(cls.table).values(create_data_list)
            await cls._execute_commit(query_insert, session=session)
        except IntegrityError:
            raise HTTPException(
                status_code=400, detail="Record with unique filed already exists"
            )

    @classmethod
    async def get_ids_by_filters(cls, session: AsyncSession, filters: dict):
        query = select(cls.table.id).filter_by(**filters)
        res = await session.execute(query)
        return res.scalars().all()

    @classmethod
    async def update_by_dict_data(
        cls,
        pk: int,
        input_data: dict,
        session: AsyncSession,
    ) -> Union[table, HTTPException]:
        """Update object by specified primary key"""
        retrieved_obj = await cls.retrieve(pk, session)
        query = update(cls.table).where(cls.get_pk_attr() == pk).values(**input_data)
        await cls._execute_commit(query, session)
        return retrieved_obj

    @classmethod
    async def update_first(
        cls,
        input_data: update_scheme,
        session: AsyncSession,
        partial: bool = False,
    ) -> Union[table, HTTPException]:
        """Update first by specified primary key"""
        retrieved_obj = await cls.get_first(session=session)
        cls._check_object(retrieved_obj)
        query = (
            update(cls.table)
            .where(cls.get_pk_attr() == retrieved_obj.id)
            .values(**input_data.dict(exclude_unset=partial))
        )
        await cls._execute_commit(query, session)
        return retrieved_obj

    @classmethod
    async def create_by_dict(
        cls,
        input_data: create_scheme,
        session: AsyncSession,
        http_exc_text: str = "Record with some unique data exists",
    ):
        """Create model"""
        try:
            obj = cls.table(**input_data)
            session.add(obj)
            await session.commit()
        except IntegrityError:
            raise HTTPException(detail=http_exc_text, status_code=400)
        await session.refresh(obj)
        return obj
