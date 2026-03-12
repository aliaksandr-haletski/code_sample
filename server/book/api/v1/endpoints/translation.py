from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.schemas.translation_schema import TranslationCreate, TranslationUpdate, TranslationRead
from server.book.services.translation_service import TranslationService
from server.core.postgres.setup_db import get_session
from server.user.decorators.permissions_decorator import permission_required
from server.user.enums.user_enums import UserTypeEnum
from server.user.services import jwt_auth

router = APIRouter()

@router.get("/", response_model=Page[TranslationRead])
async def read_translations(
    language_id: int = None,
    ids: str = Query(None, description="Filter translations by comma-separated list of IDs (e.g., '1,2,3,4')"),
    db: AsyncSession = Depends(get_session)
):
    # Parse ids string to list of integers
    ids_list = None
    if ids:
        try:
            ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
    
    # Filter translations by language_id and ids if provided
    translations = await TranslationService.get_multi(db, language_id=language_id, ids=ids_list)
    
    return paginate(translations)

@router.get("/{translation_id}", response_model=TranslationRead)
async def read_translation(translation_id: int, db: AsyncSession = Depends(get_session)):
    translation = await TranslationService.get(db, translation_id)
    if not translation:
        raise HTTPException(status_code=404, detail="Translation not found")
    return translation

@router.post("/", response_model=TranslationRead)
@permission_required(UserTypeEnum.admin)
async def create_translation(translation_in: TranslationCreate, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    return await TranslationService.create(db, translation_in)

@router.put("/{translation_id}", response_model=TranslationRead)
@permission_required(UserTypeEnum.admin)
async def update_translation(translation_id: int, translation_in: TranslationUpdate, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    translation = await TranslationService.get(db, translation_id)
    if not translation:
        raise HTTPException(status_code=404, detail="Translation not found")
    return await TranslationService.update(db, translation, translation_in)

@router.delete("/{translation_id}", response_model=TranslationRead)
@permission_required(UserTypeEnum.admin)
async def delete_translation(translation_id: int, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    translation = await TranslationService.remove(db, translation_id)
    if not translation:
        raise HTTPException(status_code=404, detail="Translation not found")
    return translation 

add_pagination(router) 