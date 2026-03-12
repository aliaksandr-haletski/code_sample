from typing import List, Optional, Union
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.core.postgres.setup_db import get_session
from server.book.schemas.book_mark_schema import BookMarkCreate, BookMarkUpdate, BookMarkRead
from server.book.services.book_mark_service import BookMarkService
from server.user.decorators.permissions_decorator import permission_required
from server.user.enums.user_enums import UserTypeEnum
from server.user.services import jwt_auth

router = APIRouter()


@router.get("/", response_model=Page[BookMarkRead])
async def read_bookmarks(
    user_id: int = None,
    book_id: int = None,
    chapter_id: int = None,
    verse_id: int = None,
    ids: str = Query(None, description="Filter bookmarks by comma-separated list of IDs (e.g., '1,2,3,4')"),
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    # Parse ids string to list of integers
    ids_list = None
    if ids:
        try:
            ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
    
    # Extract user info from JWT token
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    current_user_type = current_user.type_ if current_user else None
    
    # If user is not admin, force filter by current user's ID
    if current_user_type != UserTypeEnum.admin:
        user_id = current_user_id
    
    bookmarks = await BookMarkService.get_multi(db, user_id=user_id, book_id=book_id, chapter_id=chapter_id, verse_id=verse_id, ids=ids_list)
    
    return paginate(bookmarks)


@router.get("/{bookmark_id}", response_model=BookMarkRead)
async def read_bookmark(bookmark_id: Union[int, UUID] = None, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    # Extract user info from JWT token
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    current_user_type = current_user.type_.value if current_user else None
    
    if isinstance(bookmark_id, int):
        bookmark = await BookMarkService.get(db, bookmark_id=bookmark_id)
    elif isinstance(bookmark_id, UUID):
        bookmark = await BookMarkService.get(db, bookmark_uid=bookmark_id)
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid bookmark ID")
    
    if not bookmark:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found")
    
    # Check if user can access this bookmark (admin or owner)
    if current_user_type != "admin" and bookmark.user_id != current_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    
    return bookmark


@router.post("/", response_model=BookMarkRead)
async def create_bookmark(bookmark_data: BookMarkCreate, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    # Extract user info from JWT token
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    
    if not current_user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not authenticated")
    
    # Set the current user as the owner of the bookmark
    bookmark_data_dict = bookmark_data.model_dump()
    bookmark_data_dict["user_id"] = current_user_id
    
    try:
        bookmark = await BookMarkService.create(db, BookMarkCreate(**bookmark_data_dict))
        
        # Add user activity for creating bookmark
        from server.user.services.user_activity_service import UserActivityService
        await UserActivityService.add_activity(
            db=db,
            user_id=current_user_id,
            is_active=True
        )
        
        return bookmark
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.put("/{bookmark_id}", response_model=BookMarkRead)
async def update_bookmark(bookmark_id: Union[int, UUID], bookmark_data: BookMarkUpdate, db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    # Extract user info from JWT token
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    current_user_type = current_user.type_.value if current_user else None
    
    # Get the bookmark
    if isinstance(bookmark_id, int):
        bookmark = await BookMarkService.get(db, bookmark_id=bookmark_id)
    elif isinstance(bookmark_id, UUID):
        bookmark = await BookMarkService.get(db, bookmark_uid=bookmark_id)
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid bookmark ID")
    
    if not bookmark:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found")
    
    # Check if user can update this bookmark (admin or owner)
    if current_user_type != "admin" and bookmark.user_id != current_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the bookmark owner or admin can update it")
    
    # Update the bookmark
    try:
        if isinstance(bookmark_id, int):
            return await BookMarkService.update(db, bookmark_id=bookmark_id, bookmark_data=bookmark_data)
        else:
            return await BookMarkService.update(db, bookmark_uid=bookmark_id, bookmark_data=bookmark_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))



@router.delete("/{bookmark_id}")
async def delete_bookmark(bookmark_id: Union[int, UUID], db: AsyncSession = Depends(get_session), user_permissions=Depends(jwt_auth)):
    # Extract user info from JWT token
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    current_user_type = current_user.type_.value if current_user else None
    
    # Get the bookmark first to check ownership
    if isinstance(bookmark_id, int):
        bookmark = await BookMarkService.get(db, bookmark_id=bookmark_id)
    elif isinstance(bookmark_id, UUID):
        bookmark = await BookMarkService.get(db, bookmark_uid=bookmark_id)
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid bookmark ID")
    
    if not bookmark:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found")
    
    # Check if user can delete this bookmark (admin or owner)
    if current_user_type != "admin" and bookmark.user_id != current_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the bookmark owner or admin can delete it")
    
    # Delete the bookmark
    if isinstance(bookmark_id, int):
        success = await BookMarkService.delete(db, bookmark_id=bookmark_id)
    else:
        success = await BookMarkService.delete(db, bookmark_uid=bookmark_id)
    
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found")
    return {"message": "Bookmark deleted successfully"}

add_pagination(router)
