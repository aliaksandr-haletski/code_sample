from server.core.postgres.mixins.crud import CRUDMixin
from server.payment.models.payment import Return
from server.payment.schemas.return_schema import CreateReturnSchema, UpdateReturnSchema


class ReturnCRUD(CRUDMixin):
    table = Return
    update_scheme = UpdateReturnSchema
    create_scheme = CreateReturnSchema
