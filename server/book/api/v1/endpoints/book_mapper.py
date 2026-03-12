from typing import List, Optional, Dict, Union
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.book.models.book import BookMapper
from server.book.schemas.book_mapper_schema import BookMapper as BookMapperSchema, BookMapperCreate, BookMapperUpdate, CreateVerseMappingsRequest, CreateVerseMappingsResponse
from server.book.services.book_mapper_service import BookMapperService
from server.core.postgres.setup_db import get_session
from server.user.decorators.permissions_decorator import permission_required
from server.user.enums.user_enums import UserTypeEnum
from server.user.models.user import User
from server.user.services.jwt_auth_service import jwt_auth

router = APIRouter()


@router.get("/", response_model=Page[BookMapperSchema])
async def read_book_mappers(
    from_book_id: Optional[int] = Query(None, description="Filter by from_book_id"),
    to_book_id: Optional[int] = Query(None, description="Filter by to_book_id"),
    db: AsyncSession = Depends(get_session)
):
    """Retrieve book mappers with optional filtering"""
    book_mappers = await BookMapperService.get_multi(
        db, from_book_id=from_book_id, to_book_id=to_book_id
    )
    return paginate(book_mappers)


@router.get("/{book_mapper_id}", response_model=BookMapperSchema)
async def read_book_mapper(book_mapper_id: int, db: AsyncSession = Depends(get_session)):
    """Get a specific book mapper by ID"""
    book_mapper = await BookMapperService.get(db, book_mapper_id)
    if book_mapper is None:
        raise HTTPException(status_code=404, detail="Book mapper not found")
    return book_mapper


@router.post("/", response_model=BookMapperSchema)
@permission_required(UserTypeEnum.admin)
async def create_book_mapper(
    book_mapper: BookMapperCreate, 
    db: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth)
):
    """Create a new book mapper - Admin only"""
    return await BookMapperService.create(db, obj_in=book_mapper)


@router.put("/{book_mapper_id}", response_model=BookMapperSchema)
@permission_required(UserTypeEnum.admin)
async def update_book_mapper(
    book_mapper_id: int,
    book_mapper: BookMapperUpdate,
    db: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth)
):
    """Update a book mapper - Admin only"""
    db_obj = await BookMapperService.get(db, book_mapper_id)
    if db_obj is None:
        raise HTTPException(status_code=404, detail="Book mapper not found")
    return await BookMapperService.update(db, db_obj=db_obj, obj_in=book_mapper)


@router.delete("/{book_mapper_id}")
@permission_required(UserTypeEnum.admin)
async def delete_book_mapper(
    book_mapper_id: int, 
    db: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth)
):
    """Delete a book mapper - Admin only"""
    success = await BookMapperService.delete(db, book_mapper_id)
    if not success:
        raise HTTPException(status_code=404, detail="Book mapper not found")
    return {"message": "Book mapper deleted successfully"}


@router.post("/create-verse-mappings", response_model=CreateVerseMappingsResponse)
@permission_required(UserTypeEnum.admin)
async def create_verse_mappings(
    request: CreateVerseMappingsRequest,
    db: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth)
):
    """
    Create verse mapping records for a book mapper and chapter - Admin only
    
    This endpoint creates VerseMapper records with from_verse_id and to_verse_id
    without json_mapping, serving as placeholders for future mapping data.
    
    Args:
        request: CreateVerseMappingsRequest with book_mapper_id and chapter_number
        db: Database session
        user_permissions: JWT authentication data
        
    Returns:
        CreateVerseMappingsResponse: Summary of created mappings
    """
    return await BookMapperService.create_verse_mappings(
        db, 
        request.book_mapper_id, 
        request.chapter_number
    )

add_pagination(router) 