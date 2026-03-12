import datetime
from typing import List

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.mixins.crud import CRUDMixin
from server.payment.enums.payment_enums import WeekDaysEnum
from server.payment.models.payment import Price
from server.payment.schemas.price_schema import CreatePriceSchema, UpdatePriceSchema


class PriceCRUD(CRUDMixin):
    table = Price
    create_scheme: CreatePriceSchema
    update_scheme: UpdatePriceSchema

    @classmethod
    async def bulk_update_admin_price(
        cls, session: AsyncSession, update_data_list: List[dict]
    ):
        update_query = """
                    UPDATE price
        SET
            price=CASE price.id\n
        """
        ids = []
        for update_price in update_data_list:
            id_ = update_price.get("id")
            ids.append(str(id_))
            update_query += f"WHEN {id_} THEN {update_price.get('price')}\n"
        update_query += f"END\nWHERE id IN ({','.join(ids)})"
        return await cls._execute_commit(update_query, session=session)

    @classmethod
    async def get_user_price(
        cls,
        date: datetime.date,
        session: AsyncSession,
        week_day: WeekDaysEnum,
        raise_notification: bool = True,
    ):
        query = (
            select(cls.table)
            .where(
                cls.table.week_day == week_day,
                cls.table.date == date,
            )
            .order_by(cls.table.date)
        )
        res = await session.execute(query)
        obj = res.scalars().first()
        if not obj:
            if not raise_notification:
                return
            raise HTTPException(
                status_code=404,
                detail="There is no price for selected day. Please contact the Admin.",
            )
        return obj.price
