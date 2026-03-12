import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from server.core.postgres.setup_db import get_session
from server.book.services.homework_service import HomeworkFileService
from server.book.schemas.homework_schema import (
    HomeworkFileRead, 
    HomeworkFileUploadResponse,
    HomeworkFileDownloadResponse
)
from server.user.services.jwt_auth_service import jwt_auth
from server.book.models.homework import HomeworkFile
from server.book.models.homework import Homework

logger = logging.getLogger()

router = APIRouter()


@router.post(
    "/upload/{homework_id}",
    response_model=HomeworkFileUploadResponse
)
async def upload_homework_file(
    homework_id: int,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Upload a file for homework assignment
    """
    current_user = user_permissions.get("user")
    
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Check file size (100MB limit)
    max_size = 100 * 1024 * 1024  # 100MB
    file_content = await file.read()
    if len(file_content) > max_size:
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 100MB")
    
    # Allowed file types
    allowed_extensions = {
        '.pdf', '.doc', '.docx', '.txt', '.jpg', '.jpeg', '.png', '.gif', '.svg',
        '.rtf', '.zip', '.rar', '.7z', '.xls', '.xlsx', '.csv', '.ppt', '.pptx'
        }
    file_extension = file.filename.lower().split('.')[-1] if '.' in file.filename else ''
    if f'.{file_extension}' not in allowed_extensions:
        raise HTTPException(
            status_code=400, 
            detail=f"File type not allowed. Allowed types: {', '.join(allowed_extensions)}"
        )
    
    try:
        file_service = HomeworkFileService()
        
        # Ensure S3 bucket exists
        await file_service.ensure_bucket_exists()
        
        # Upload file
        homework_file = await file_service.create(
            db=session,
            file_data=file_content,
            original_filename=file.filename,
            homework_id=homework_id,
            uploaded_by_id=current_user.id
        )
        
        return HomeworkFileUploadResponse.model_validate(homework_file)
        
    except Exception as e:
        logger.error(f"Failed to upload file: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload file")


@router.get(
    "/{file_id}/download",
    response_model=HomeworkFileDownloadResponse
)
async def get_file_download_url(
    file_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get download URL for homework file
    """
    current_user = user_permissions.get("user")
    
    try:
        file_service = HomeworkFileService()
        
        # Get file from database with related data
        query = select(HomeworkFile).options(
            selectinload(HomeworkFile.homework)
        ).where(HomeworkFile.id == file_id)
        result = await session.execute(query)
        homework_file = result.scalar_one_or_none()
        
        if not homework_file:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Check permissions (student can download their own files or files from their mentor)
        if (homework_file.uploaded_by_id != current_user.id and 
            homework_file.homework.student_id != current_user.id and
            homework_file.homework.mentor_id != current_user.id):
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Generate download URL
        download_url = await file_service.get_file_url(homework_file.s3_key)
        
        return HomeworkFileDownloadResponse(
            download_url=download_url,
            expires_in=3600,
            filename=homework_file.original_filename,
            file_size=homework_file.file_size,
            mime_type=homework_file.mime_type
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate download URL: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate download URL")


@router.delete(
    "/{file_id}"
)
async def delete_homework_file(
    file_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Delete homework file
    """
    current_user = user_permissions.get("user")
    
    try:
        file_service = HomeworkFileService()
        
        # Get file from database with related data
        query = select(HomeworkFile).options(
            selectinload(HomeworkFile.homework)
        ).where(HomeworkFile.id == file_id)
        result = await session.execute(query)
        homework_file = result.scalar_one_or_none()
        
        if not homework_file:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Check permissions (only file uploader or homework mentor can delete)
        if (homework_file.uploaded_by_id != current_user.id and 
            homework_file.homework.mentor_id != current_user.id):
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Delete file
        await file_service.remove(session, file_id)
        
        return {"message": "File deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete file: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete file")


@router.get(
    "/homework/{homework_id}",
    response_model=List[HomeworkFileRead]
)
async def get_homework_files(
    homework_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Get all files for a homework assignment
    """
    current_user = user_permissions.get("user")
    
    try:
        file_service = HomeworkFileService()
        
        # Get files for homework
        files = await file_service.get_by_homework(session, homework_id)
        
        # Check permissions (student can see files for their homework)
        if files:
            # Get homework to check permissions
            homework_query = select(Homework).where(Homework.id == homework_id)
            homework_result = await session.execute(homework_query)
            homework = homework_result.scalar_one_or_none()
            
            if not homework:
                raise HTTPException(status_code=404, detail="Homework not found")
            
            if homework.student_id != current_user.id and homework.mentor_id != current_user.id:
                raise HTTPException(status_code=403, detail="Access denied")
        
        return files
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get homework files: {e}")
        raise HTTPException(status_code=500, detail="Failed to get homework files")
