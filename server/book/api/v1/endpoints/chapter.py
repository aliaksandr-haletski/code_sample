from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence, Optional
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.api.v1.paginations import LargePage, LargeSizeParams
from server.book.schemas.chapter_schema import ChapterCreate, ChapterUpdate, ChapterRead
from server.book.services.chapter_service import ChapterService
from server.core.postgres.setup_db import get_session

router = APIRouter()


@router.get("/", response_model=LargePage[ChapterRead])
async def read_chapters(
    book_id: Optional[int] = None,
    order: Optional[int] = None,
    name: Optional[str] = None,
    ids: str = Query(None, description="Filter chapters by comma-separated list of IDs (e.g., '1,2,3,4')"),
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
    
    # Filter chapters by book_id, order, name, and ids if provided
    chapters = await ChapterService.get_multi(db, book_id=book_id, order=order, name=name, ids=ids_list)
    
    return paginate(chapters, params=params)


@router.get("/{chapter_id}", response_model=ChapterRead)
async def read_chapter(chapter_id: int, db: AsyncSession = Depends(get_session)):
    chapter = await ChapterService.get(db, chapter_id)
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return chapter


@router.post("/", response_model=ChapterRead)
async def create_chapter(chapter_in: ChapterCreate, db: AsyncSession = Depends(get_session)):
    return await ChapterService.create(db, chapter_in)


@router.put("/{chapter_id}", response_model=ChapterRead)
async def update_chapter(chapter_id: int, chapter_in: ChapterUpdate, db: AsyncSession = Depends(get_session)):
    chapter = await ChapterService.get(db, chapter_id)
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return await ChapterService.update(db, chapter, chapter_in)


@router.delete("/{chapter_id}", response_model=ChapterRead)
async def delete_chapter(chapter_id: int, db: AsyncSession = Depends(get_session)):
    chapter = await ChapterService.remove(db, chapter_id)
    if not chapter:
        raise HTTPException(status_code=404, detail="Chapter not found")
    return chapter 

add_pagination(router)
