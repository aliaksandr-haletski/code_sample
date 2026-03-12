import sqlalchemy as sa
from sqlalchemy import false
from sqlalchemy.orm import relationship

from server.core.postgres.models.base_model import BaseTimeStampedUUIDModel, BaseUUIDModel
from server.payment.enums.payment_enums import PaymentMethodEnum


class Payment(BaseTimeStampedUUIDModel):
    __tablename__ = "payment"
    id = sa.Column(sa.Integer, primary_key=True)

    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=True)
    amount = sa.Column(sa.Integer, nullable=False)
    payment_method = sa.Column(
        sa.Enum(PaymentMethodEnum),
        nullable=False,
        default=PaymentMethodEnum.card.value,
        server_default=PaymentMethodEnum.card.value,
    )
    stripe_amount = sa.Column(sa.Integer, nullable=False, default=0, server_default="0")
    vat_amount = sa.Column(sa.Integer, nullable=False, default=0, server_default="0")

    tip = sa.Column(sa.Integer, nullable=False, default=0, server_default="0")
    failed = sa.Column(
        sa.Boolean, nullable=False, default=False, server_default=false()
    )

    returns = relationship("Return", back_populates="payment")

    payment_intent_id = sa.Column(sa.String(), unique=True, nullable=True)


class Return(BaseTimeStampedUUIDModel):
    __tablename__ = "return"
    id = sa.Column(sa.Integer, primary_key=True)
    amount = sa.Column(sa.Integer, nullable=False)
    payment_id = sa.Column(
        sa.ForeignKey("payment.id", ondelete="CASCADE"), nullable=False
    )
    stripe_refund_id = sa.Column(
        sa.String(),
        nullable=True,
        default="fake_stripe_ref_id",
        server_default="fake_stripe_ref_id",
    )
    payment = relationship("Payment", back_populates="returns")


class Price(BaseUUIDModel):
    __tablename__ = "price"
    id = sa.Column(sa.Integer, primary_key=True)
    date = sa.Column(sa.Date(), nullable=True)
    price = sa.Column(sa.Integer, nullable=False)
