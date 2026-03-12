from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence, Optional, List
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.schemas.verse_schema import VerseMapperCreate, VerseMapperUpdate, VerseMapperRead
from server.book.services.verse_service import VerseMapperService
from server.core.postgres.setup_db import get_session

router = APIRouter()

@router.get("/", response_model=Page[VerseMapperRead])
async def read_verse_mappers(
    from_verse_id: Optional[int] = None,
    to_verse_id: Optional[int] = None,
    ids: str = Query(None, description="Filter verse mappers by comma-separated list of IDs (e.g., '1,2,3,4')"),
    db: AsyncSession = Depends(get_session)
):
    # Parse ids string to list of integers
    ids_list = None
    if ids:
        try:
            ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
    
    # Filter verse mappers by from_verse_id, to_verse_id, and ids if provided
    verse_mappers = await VerseMapperService.get_multi(db, from_verse_id=from_verse_id, to_verse_id=to_verse_id, ids=ids_list)
    return paginate(verse_mappers)

@router.get("/{verse_mapper_id}", response_model=VerseMapperRead)
async def read_verse_mapper(verse_mapper_id: int, db: AsyncSession = Depends(get_session)):
    verse_mapper = await VerseMapperService.get(db, verse_mapper_id)
    if not verse_mapper:
        raise HTTPException(status_code=404, detail="VerseMapper not found")
    return verse_mapper

@router.post("/", response_model=VerseMapperRead)
async def create_verse_mapper(verse_mapper_in: VerseMapperCreate, db: AsyncSession = Depends(get_session)):
    return await VerseMapperService.create(db, verse_mapper_in)

@router.put("/{verse_mapper_id}", response_model=VerseMapperRead)
async def update_verse_mapper(verse_mapper_id: int, verse_mapper_in: VerseMapperUpdate, db: AsyncSession = Depends(get_session)):
    verse_mapper = await VerseMapperService.get(db, verse_mapper_id)
    if not verse_mapper:
        raise HTTPException(status_code=404, detail="VerseMapper not found")
    return await VerseMapperService.update(db, verse_mapper, verse_mapper_in)

@router.delete("/{verse_mapper_id}", response_model=VerseMapperRead)
async def delete_verse_mapper(verse_mapper_id: int, db: AsyncSession = Depends(get_session)):
    verse_mapper = await VerseMapperService.remove(db, verse_mapper_id)
    if not verse_mapper:
        raise HTTPException(status_code=404, detail="VerseMapper not found")
    return verse_mapper

add_pagination(router)
