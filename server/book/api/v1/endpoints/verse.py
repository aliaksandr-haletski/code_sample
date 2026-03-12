from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence, List
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.api.v1.paginations import LargePage, LargeSizeParams
from server.book.schemas.verse_schema import VerseCreate, VerseUpdate, VerseRead
from server.book.services.verse_service import VerseService
from server.core.postgres.setup_db import get_session

router = APIRouter()

@router.get("/", response_model=LargePage[VerseRead])
async def read_verses(
    book_id: int = None,
    chapter_id: int = None,
    order: int = None,
    name: str = None,
    chapter_order: int = None,
    ids: str = Query(None, description="Filter verses by comma-separated list of IDs (e.g., '1,2,3,4')"),
    params: LargeSizeParams = Depends(),
    db: AsyncSession = Depends(get_session)
):
    # Parse ids string to list of integers
    ids_list = None
    if ids:
        try:
            ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
    
    # Filter verses by book_id, chapter_id, order, name, chapter_order, and ids if provided
    verses = await VerseService.get_multi(db, book_id=book_id, chapter_id=chapter_id, order=order, name=name, chapter_order=chapter_order, ids=ids_list)
    
    return paginate(verses, params=params)

@router.get("/{verse_id}", response_model=VerseRead)
async def read_verse(verse_id: int, db: AsyncSession = Depends(get_session)):
    verse = await VerseService.get(db, verse_id)
    if not verse:
        raise HTTPException(status_code=404, detail="Verse not found")
    return verse

@router.post("/", response_model=VerseRead)
async def create_verse(verse_in: VerseCreate, db: AsyncSession = Depends(get_session)):
    return await VerseService.create(db, verse_in)

@router.put("/{verse_id}", response_model=VerseRead)
async def update_verse(verse_id: int, verse_in: VerseUpdate, db: AsyncSession = Depends(get_session)):
    verse = await VerseService.get(db, verse_id)
    if not verse:
        raise HTTPException(status_code=404, detail="Verse not found")
    return await VerseService.update(db, verse, verse_in)

@router.delete("/{verse_id}", response_model=VerseRead)
async def delete_verse(verse_id: int, db: AsyncSession = Depends(get_session)):
    verse = await VerseService.remove(db, verse_id)
    if not verse:
        raise HTTPException(status_code=404, detail="Verse not found")
    return verse 

add_pagination(router) 