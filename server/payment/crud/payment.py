from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from server.core.postgres.mixins.crud import CRUDMixin
from server.payment.models.payment import Payment
from server.payment.schemas.payment_schema import (
    CreatePaymentSchema,
    UpdatePaymentSchema,
)


class PaymentCRUD(CRUDMixin):
    table = Payment
    update_scheme = UpdatePaymentSchema
    create_scheme = CreatePaymentSchema

    @classmethod
    async def get_by_id(cls, session: AsyncSession, pk: int):
        query = select(cls.table).where(cls.get_pk_attr() == pk)
        res = await session.execute(query)
        obj = res.scalars().first()
        cls._check_object(obj)
        return obj
