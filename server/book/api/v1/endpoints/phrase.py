from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.schemas.phrase_schema import PhraseCreate, PhraseUpdate, PhraseRead
from server.book.services.phrase_service import PhraseService
from server.core.postgres.setup_db import get_session

router = APIRouter(prefix="/phrases", tags=["phrases"])

@router.get("/", response_model=Page[PhraseRead])
async def read_phrases(db: AsyncSession = Depends(get_session)):
    phrases = await PhraseService.get_multi(db)
    return paginate(phrases)

@router.get("/{phrase_id}", response_model=PhraseRead)
async def read_phrase(phrase_id: int, db: AsyncSession = Depends(get_session)):
    phrase = await PhraseService.get(db, phrase_id)
    if not phrase:
        raise HTTPException(status_code=404, detail="Phrase not found")
    return phrase

@router.post("/", response_model=PhraseRead)
async def create_phrase(phrase_in: PhraseCreate, db: AsyncSession = Depends(get_session)):
    return await PhraseService.create(db, phrase_in)

@router.put("/{phrase_id}", response_model=PhraseRead)
async def update_phrase(phrase_id: int, phrase_in: PhraseUpdate, db: AsyncSession = Depends(get_session)):
    phrase = await PhraseService.get(db, phrase_id)
    if not phrase:
        raise HTTPException(status_code=404, detail="Phrase not found")
    return await PhraseService.update(db, phrase, phrase_in)

@router.delete("/{phrase_id}", response_model=PhraseRead)
async def delete_phrase(phrase_id: int, db: AsyncSession = Depends(get_session)):
    phrase = await PhraseService.remove(db, phrase_id)
    if not phrase:
        raise HTTPException(status_code=404, detail="Phrase not found")
    return phrase 

add_pagination(router) 