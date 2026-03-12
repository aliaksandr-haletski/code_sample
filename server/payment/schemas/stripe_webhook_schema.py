from pydantic import BaseModel


class StripeWebhookSuccessSchema(BaseModel):
    success: bool
