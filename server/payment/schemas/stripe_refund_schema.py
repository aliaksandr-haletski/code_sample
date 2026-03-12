from typing import Optional

from pydantic import BaseModel


class RefundSchema(BaseModel):
    id: str
    amount: int
    currency: str
    balance_transaction: Optional[str]
    charge: Optional[str]
    payment_intent: str
    reason: Optional[str]
    receipt_number: Optional[str]
    metadata: Optional[dict]
    status: str
    source_transfer_reversal: Optional[str]
    transfer_reversal: Optional[str]
