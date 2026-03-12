from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.schemas.language_schema import LanguageCreate, LanguageUpdate, LanguageRead
from server.book.services.language_service import LanguageService
from server.core.postgres.setup_db import get_session
from server.user.decorators.permissions_decorator import permission_required
from server.user.enums.user_enums import UserTypeEnum
from server.user.services import jwt_auth

router = APIRouter()


@router.get("/", response_model=Page[LanguageRead])
async def read_languages(code: str = None, db: AsyncSession = Depends(get_session)):
    languages = await LanguageService.get_multi(db, code=code)
    return paginate(languages)


@router.get("/{language_id}", response_model=LanguageRead)
async def read_language(language_id: int, db: AsyncSession = Depends(get_session)):
    language = await LanguageService.get(db, language_id)
    if not language:
        raise HTTPException(status_code=404, detail="Language not found")
    return language


@router.post("/", response_model=LanguageRead)
@permission_required(UserTypeEnum.admin)
async def create_language(language_in: LanguageCreate, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    return await LanguageService.create(db, language_in)


@router.put("/{language_id}", response_model=LanguageRead)
@permission_required(UserTypeEnum.admin)
async def update_language(language_id: int, language_in: LanguageUpdate, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    language = await LanguageService.get(db, language_id)
    if not language:
        raise HTTPException(status_code=404, detail="Language not found")
    return await LanguageService.update(db, language, language_in)


@router.delete("/{language_id}", response_model=LanguageRead)
@permission_required(UserTypeEnum.admin)
async def delete_language(language_id: int, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    language = await LanguageService.remove(db, language_id)
    if not language:
        raise HTTPException(status_code=404, detail="Language not found")
    return language 

add_pagination(router) 