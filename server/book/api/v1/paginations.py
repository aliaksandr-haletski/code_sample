from typing import Optional, Any, Generic
from fastapi import Query
from fastapi_pagination.bases import AbstractParams, BasePage
from fastapi_pagination.types import GreaterEqualOne, GreaterEqualZero
from pydantic import BaseModel
from math import ceil
from collections.abc import Sequence as SequenceType
from typing_extensions import TypeVar

TAny = TypeVar("TAny", default=Any)


class LargeSizeParams(BaseModel, AbstractParams):
    page: int = Query(1, ge=1, description="Page number")
    size: int = Query(50, ge=1, le=200, description="Page size")

    def to_raw_params(self):
        from fastapi_pagination.bases import RawParams
        return RawParams(
            limit=self.size if self.size is not None else None,
            offset=self.size * (self.page - 1) if self.page is not None and self.size is not None else None,
        )


class LargePage(BasePage[TAny], Generic[TAny]):
    page: GreaterEqualOne
    size: GreaterEqualOne
    pages: GreaterEqualZero

    __params_type__ = LargeSizeParams

    @classmethod
    def create(
        cls,
        items: SequenceType[TAny],
        params: AbstractParams,
        *,
        total: Optional[int] = None,
        **kwargs: Any,
    ) -> "LargePage[TAny]":
        if not isinstance(params, LargeSizeParams):
            raise TypeError("LargePage should be used with LargePage")

        size = params.size if params.size is not None else (total or None)
        page = params.page if params.page is not None else 1

        if size in {0, None}:
            pages = 0
        elif total is not None:
            pages = ceil(total / size)
        else:
            pages = None

        from fastapi_pagination.utils import create_pydantic_model
        return create_pydantic_model(
            cls,
            total=total,
            items=items,
            page=page,
            size=size,
            pages=pages,
            **kwargs,
        )

