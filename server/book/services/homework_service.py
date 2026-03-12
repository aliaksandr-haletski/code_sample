import logging
import mimetypes
from typing import List, Optional, Union
from uuid import UUID
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, and_, desc, case

from server.book.models.homework import Homework, HomeworkFile
from server.book.models.book import Message
from server.book.schemas.homework_schema import HomeworkCreate, HomeworkUpdate, HomeworkFileCreate
from server.book.enums.book_enums import HomeworkStatusEnum
from server.book.services.homework_status_validator import HomeworkStatusValidator
from server.core.aws.s3.homework_file_manager import HomeworkFileManager
from fastapi import HTTPException

logger = logging.getLogger()


class HomeworkService:
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        student_id: Optional[int] = None,
        mentor_id: Optional[int] = None,
        book_id: Optional[int] = None,
        status: Optional[Union[HomeworkStatusEnum, List[HomeworkStatusEnum]]] = None,
        is_archived: Optional[bool] = None,
        ids: Optional[List[int]] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[Homework]:
        """Get multiple homeworks with filters and sorting"""
        query = select(Homework).options(
            selectinload(Homework.files),
            selectinload(Homework.student),
            selectinload(Homework.mentor),
            selectinload(Homework.book)
        )
        
        # Apply filters
        conditions = []
        
        if student_id:
            conditions.append(Homework.student_id == student_id)
        
        if mentor_id:
            conditions.append(Homework.mentor_id == mentor_id)
        
        if book_id:
            conditions.append(Homework.book_id == book_id)
        
        if status:
            if isinstance(status, list):
                # Filter by multiple statuses
                conditions.append(Homework.status.in_(status))
            else:
                # Filter by single status
                conditions.append(Homework.status == status)
        
        if is_archived is not None:
            conditions.append(Homework.is_archived == is_archived)
        
        if ids is not None:
            conditions.append(Homework.id.in_(ids))
        
        if conditions:
            query = query.where(and_(*conditions))
        
        # Apply sorting
        sort_field = getattr(Homework, sort_by, Homework.created_at)
        if sort_order == "asc":
            query = query.order_by(
                case((Homework.is_archived == True, 1), else_=0), sort_field)
        else:
            query = query.order_by(
                case((Homework.is_archived == True, 1), else_=0), desc(sort_field))
        
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get(
        db: AsyncSession,
        homework_id: Union[int, UUID]
    ) -> Optional[Homework]:
        """Get a single homework"""
        query = select(Homework).options(
            selectinload(Homework.files),
            selectinload(Homework.student),
            selectinload(Homework.mentor),
            selectinload(Homework.book)
        )
        
        if isinstance(homework_id, UUID):
            query = query.where(Homework.uid == homework_id)
        else:
            query = query.where(Homework.id == homework_id)
        
        result = await db.execute(query)
        homework = result.scalar_one_or_none()
        
        # Generate s3_url for files if homework exists
        if homework and homework.files:
            s3_manager = HomeworkFileManager()
            for file in homework.files:
                try:
                    file.s3_url = await s3_manager.get_file_url(file.s3_key)
                except Exception as e:
                    logger.error(f"Failed to generate URL for file {file.id}: {e}")
                    file.s3_url = None
        
        return homework

    @staticmethod
    async def create(db: AsyncSession, obj_in: HomeworkCreate) -> Homework:
        """Create a new homework"""
        data = obj_in.model_dump()
        db_obj = Homework(**data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(
        db: AsyncSession,
        db_obj: Homework,
        obj_in: HomeworkUpdate,
        user_type=None
    ) -> Homework:
        """Update a homework with status transition validation"""
        update_data = obj_in.model_dump(exclude_unset=True)
        
        # Validate status transition if status is being updated
        if 'status' in update_data:
            new_status = update_data['status']
            current_status = db_obj.status
            
            # Validate the status transition
            if not HomeworkStatusValidator.is_valid_transition(current_status, new_status, user_type):
                error_info = HomeworkStatusValidator.get_transition_error_info(current_status, new_status, user_type)
                raise HTTPException(status_code=400, detail=error_info)
            
            logger.info(f"Homework {db_obj.id}: Status transition from '{current_status.name}' to '{new_status.name}' by user type: {user_type}")
            
            # Set completed_at when transitioning to completed status
            if new_status == HomeworkStatusEnum.completed:
                update_data['completed_at'] = datetime.now(timezone.utc).replace(tzinfo=None)
                logger.info(f"Homework {db_obj.id}: Set completed_at to {update_data['completed_at']}")
        
        # Apply updates
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, homework_id: Union[int, UUID]) -> Optional[Homework]:
        """Remove a homework and all its files from S3"""
        query = select(Homework).options(selectinload(Homework.files))
        if isinstance(homework_id, UUID):
            query = query.where(Homework.uid == homework_id)
        else:
            query = query.where(Homework.id == homework_id)
        
        result = await db.execute(query)
        obj = result.scalar_one_or_none()
        
        if obj:
            # Delete files from S3 first
            file_service = HomeworkFileService()
            for file in obj.files:
                try:
                    await file_service.s3_manager.delete_homework_file(file.s3_key)
                    logger.info(f"Deleted file from S3: {file.s3_key}")
                except Exception as e:
                    logger.error(f"Failed to delete file from S3 {file.s3_key}: {e}")
                    # Continue with deletion even if S3 deletion fails
            
            # Delete from database (files will be deleted due to CASCADE)
            await db.delete(obj)
            await db.commit()
            logger.info(f"Deleted homework {homework_id} and {len(obj.files)} files")
        
        return obj

    @staticmethod
    async def calculate_unread_messages_count(
        db: AsyncSession,
        homework_id: int,
        user_id: int
    ) -> int:
        """Calculate number of unread messages for a specific homework and user.
        Counts all unread messages sent TO the user, including self-sent messages.
        """
        query = select(Message).where(
            and_(
                Message.homework_id == homework_id,
                Message.to_user_id == user_id,  # Messages sent TO the user
                Message.is_read == False
            )
        )
        result = await db.execute(query)
        messages = result.scalars().all()
        return len(messages)

    @staticmethod
    async def get_homeworks_with_unread_counts(
        db: AsyncSession,
        current_user_id: int,
        student_id: Optional[int] = None,
        mentor_id: Optional[int] = None,
        book_id: Optional[int] = None,
        status: Optional[Union[HomeworkStatusEnum, List[HomeworkStatusEnum]]] = None,
        is_archived: Optional[bool] = None,
        has_unread_messages: Optional[bool] = None,
        ids: Optional[List[int]] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> List[Homework]:
        """Get homeworks with calculated unread messages count for the current user"""
        homeworks = await HomeworkService.get_multi(
            db=db,
            student_id=student_id,
            mentor_id=mentor_id,
            book_id=book_id,
            status=status,
            is_archived=is_archived,
            ids=ids,
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        # Calculate unread messages count for each homework
        filtered_homeworks = []
        for homework in homeworks:
            unread_count = await HomeworkService.calculate_unread_messages_count(
                db, homework.id, current_user_id
            )
            
            # Apply filter for unread messages if specified
            if has_unread_messages is not None:
                if has_unread_messages and unread_count > 0:
                    filtered_homeworks.append((homework, unread_count))
                elif not has_unread_messages and unread_count == 0:
                    filtered_homeworks.append((homework, unread_count))
            else:
                filtered_homeworks.append((homework, unread_count))
        
        return filtered_homeworks


class HomeworkFileService:
    def __init__(self):
        self.s3_manager = HomeworkFileManager()
    
    async def get_by_homework(
        self,
        db: AsyncSession,
        homework_id: int
    ) -> List[HomeworkFile]:
        """Get all files for a homework"""
        query = select(HomeworkFile).where(HomeworkFile.homework_id == homework_id)
        result = await db.execute(query)
        files = result.scalars().all()
        
        # Generate pre-signed URLs for each file
        for file in files:
            try:
                file.s3_url = await self.s3_manager.get_file_url(file.s3_key)
            except Exception as e:
                logger.error(f"Failed to generate URL for file {file.id}: {e}")
                file.s3_url = None
        
        return files

    async def create(
        self, 
        db: AsyncSession, 
        file_data: bytes,
        original_filename: str,
        homework_id: int,
        uploaded_by_id: int
    ) -> HomeworkFile:
        """Create a new homework file with S3 upload"""
        try:
            # Upload file to S3
            s3_key, filename, file_size = await self.s3_manager.upload_homework_file(
                file_data=file_data,
                original_filename=original_filename,
                homework_id=homework_id,
                user_id=uploaded_by_id
            )
            
            # Determine MIME type
            mime_type, _ = mimetypes.guess_type(original_filename)
            
            # Create database record
            db_obj = HomeworkFile(
                filename=filename,
                original_filename=original_filename,
                file_size=file_size,
                mime_type=mime_type,
                s3_bucket=self.s3_manager.bucket_name,
                s3_key=s3_key,
                homework_id=homework_id,
                uploaded_by_id=uploaded_by_id
            )
            
            db.add(db_obj)
            await db.commit()
            await db.refresh(db_obj)
            
            # Generate pre-signed URL
            db_obj.s3_url = await self.s3_manager.get_file_url(s3_key)
            
            return db_obj
            
        except Exception as e:
            logger.error(f"Failed to create homework file: {e}")
            raise

    async def remove(self, db: AsyncSession, file_id: Union[int, UUID]) -> Optional[HomeworkFile]:
        """Remove a homework file from both database and S3"""
        query = select(HomeworkFile)
        if isinstance(file_id, UUID):
            query = query.where(HomeworkFile.uid == file_id)
        else:
            query = query.where(HomeworkFile.id == file_id)
        
        result = await db.execute(query)
        obj = result.scalar_one_or_none()
        
        if obj:
            try:
                # Delete from S3 first
                await self.s3_manager.delete_homework_file(obj.s3_key)
                
                # Then delete from database
                await db.delete(obj)
                await db.commit()
                
                logger.info(f"File {obj.id} deleted from S3 and database")
                
            except Exception as e:
                logger.error(f"Failed to delete file {obj.id}: {e}")
                # Still delete from database even if S3 deletion fails
                await db.delete(obj)
                await db.commit()
        
        return obj

    async def get_file_url(self, s3_key: str, expires_in: int = 3600) -> str:
        """Generate pre-signed URL for file download"""
        return await self.s3_manager.get_file_url(s3_key, expires_in)

    async def ensure_bucket_exists(self) -> bool:
        """Ensure S3 bucket exists"""
        return await self.s3_manager.ensure_bucket_exists()
