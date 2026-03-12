import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.book.models.book import Message, MessageFile
from server.book.schemas.message_schema import MessageFileCreate, MessageFileRead, MessageFileUpdate, MessageFileUploadResponse
from server.book.services.message_service import MessageService
from server.book.services.message_file_service import MessageFileService
from server.core.postgres.setup_db import get_session
from server.user.services import jwt_auth
from server.user.enums.user_enums import UserTypeEnum

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/upload/{message_id}", response_model=MessageFileUploadResponse)
async def upload_message_file(
    message_id: int,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Upload a file to a message
    
    Args:
        message_id: ID of the message to attach file to
        file: File to upload
        
    Returns:
        MessageFileRead object with file details
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if message exists and user has access
        message = await MessageService.get(session, current_user.id, message_id)
        if not message:
            raise HTTPException(status_code=404, detail="Message not found")
        
        # Check permissions - user must be sender or receiver of the message
        if message.from_user_id != current_user.id and message.to_user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Read file data
        file_data = await file.read()
        
        # Create file record
        file_create = MessageFileCreate(
            message_id=message_id,
            filename="",  # Will be set by service
            original_filename=file.filename,
            file_size=len(file_data),
            mime_type=file.content_type,
            s3_bucket="",  # Will be set by service
            s3_key="",  # Will be set by service
            uploaded_by_id=current_user.id
        )
        
        # Upload file
        file_service = MessageFileService()
        uploaded_file = await file_service.create(
            db=session,
            obj_in=file_create,
            file_data=file_data,
            original_filename=file.filename,
            user_id=current_user.id
        )
        
        # Add user activity for uploading message file
        from server.user.services.user_activity_service import UserActivityService
        await UserActivityService.add_activity(
            db=session,
            user_id=current_user.id,
            is_active=True
        )
        
        return uploaded_file
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to upload message file: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload file")


@router.get("/{file_id}", response_model=MessageFileUploadResponse)
async def get_message_file(
    file_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get message file by ID
    
    Args:
        file_id: ID of the file to retrieve
        
    Returns:
        MessageFileRead object with file details
    """
    try:
        current_user = user_permissions.get("user")
        
        file_service = MessageFileService()
        file_obj = await file_service.get(session, file_id)
        
        if not file_obj:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Check permissions - user must have access to the message
        message = await MessageService.get(session, current_user.id, file_obj.message_id)
        if not message:
            raise HTTPException(status_code=403, detail="Access denied")
        
        return file_obj
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get message file {file_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get file")


@router.get("/message/{message_id}", response_model=Page[MessageFileUploadResponse])
async def get_message_files(
    message_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get all files for a specific message
    
    Args:
        message_id: ID of the message
        
    Returns:
        Paginated list of MessageFileRead objects
    """
    try:
        current_user = user_permissions.get("user")
        
        # Check if message exists and user has access
        message = await MessageService.get(session, current_user.id, message_id)
        if not message:
            raise HTTPException(status_code=404, detail="Message not found")
        
        # Get files for the message
        file_service = MessageFileService()
        files = await file_service.get_by_message(session, message_id)
        
        return paginate(files)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get message files for message {message_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get files")


@router.get("/messages/", response_model=Page[MessageFileUploadResponse])
async def get_message_files_by_message_ids(
    ids: str = Query(..., description="Filter message files by comma-separated list of message IDs (e.g., '1,2,3,4')"),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get all files for multiple messages
    
    Args:
        ids: Comma-separated list of message IDs
        
    Returns:
        Paginated list of MessageFileRead objects
    """
    try:
        current_user = user_permissions.get("user")
        
        # Parse ids string to list of integers
        try:
            message_ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
        
        if not message_ids_list:
            raise HTTPException(status_code=400, detail="At least one message ID must be provided")
        
        # Check if all messages exist and user has access to them
        accessible_message_ids = []
        for message_id in message_ids_list:
            message = await MessageService.get(session, current_user.id, message_id)
            if message:
                accessible_message_ids.append(message_id)
        
        if not accessible_message_ids:
            raise HTTPException(status_code=404, detail="No accessible messages found")
        
        # Get files for all accessible messages
        file_service = MessageFileService()
        files = await file_service.get_by_messages(session, accessible_message_ids)
        
        return paginate(files)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get message files for messages {ids}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get files")


@router.put("/{file_id}", response_model=MessageFileUploadResponse)
async def update_message_file(
    file_id: int,
    file_update: MessageFileUpdate,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Update message file metadata
    
    Args:
        file_id: ID of the file to update
        file_update: Update data
        
    Returns:
        Updated MessageFileRead object
    """
    try:
        current_user = user_permissions.get("user")
        
        file_service = MessageFileService()
        file_obj = await file_service.get(session, file_id)
        
        if not file_obj:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Check permissions - user must be the uploader or have access to the message
        if file_obj.uploaded_by_id != current_user.id:
            message = await MessageService.get(session, current_user.id, file_obj.message_id)
            if not message:
                raise HTTPException(status_code=403, detail="Access denied")
        
        # Update file
        updated_file = await file_service.update(session, file_obj, file_update)
        
        return updated_file
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update message file {file_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update file")


@router.delete("/{file_id}")
async def delete_message_file(
    file_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Delete message file
    
    Args:
        file_id: ID of the file to delete
        
    Returns:
        Success message
    """
    try:
        current_user = user_permissions.get("user")
        
        file_service = MessageFileService()
        file_obj = await file_service.get(session, file_id)
        
        if not file_obj:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Check permissions - user must be the uploader or have access to the message
        if file_obj.uploaded_by_id != current_user.id:
            message = await MessageService.get(session, current_user.id, file_obj.message_id)
            if not message:
                raise HTTPException(status_code=403, detail="Access denied")
        
        # Delete file
        success = await file_service.remove(session, file_id)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete file")
        
        return {"message": "File deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete message file {file_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete file")


add_pagination(router)
