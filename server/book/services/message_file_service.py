import logging
import mimetypes
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from server.book.models.book import MessageFile
from server.book.schemas.message_schema import MessageFileCreate, MessageFileUpdate
from server.core.aws.s3.message_file_manager import MessageFileManager

logger = logging.getLogger()


class MessageFileService:
    """Service for managing message files"""
    
    def __init__(self):
        self.file_manager = MessageFileManager()
    
    async def create(
        self, 
        db: AsyncSession, 
        obj_in: MessageFileCreate,
        file_data: bytes,
        original_filename: str,
        user_id: int
    ) -> MessageFile:
        """
        Create a new message file
        
        Args:
            db: Database session
            obj_in: Message file creation data
            file_data: File content as bytes
            original_filename: Original filename from user
            user_id: ID of the user uploading the file
            
        Returns:
            Created MessageFile object
        """
        try:
            # Upload file to S3
            s3_key, filename, file_size = await self.file_manager.upload_message_file(
                file_data=file_data,
                original_filename=original_filename,
                message_id=obj_in.message_id,
                user_id=user_id
            )
            
            # Determine MIME type
            mime_type, _ = mimetypes.guess_type(original_filename)
            
            # Create file record in database
            file_obj = MessageFile(
                filename=filename,
                original_filename=original_filename,
                file_size=file_size,
                mime_type=mime_type,
                s3_bucket=self.file_manager.bucket_name,
                s3_key=s3_key,
                message_id=obj_in.message_id,
                uploaded_by_id=user_id
            )
            
            db.add(file_obj)
            await db.commit()
            await db.refresh(file_obj)
            
            # Generate S3 URL
            file_obj.s3_url = await self.file_manager.get_file_url(s3_key)
            
            logger.info(f"Message file created successfully: {file_obj.id}")
            return file_obj
            
        except Exception as e:
            logger.error(f"Failed to create message file: {e}")
            await db.rollback()
            raise
    
    async def get(self, db: AsyncSession, file_id: int) -> Optional[MessageFile]:
        """
        Get message file by ID
        
        Args:
            db: Database session
            file_id: File ID
            
        Returns:
            MessageFile object or None
        """
        result = await db.execute(
            select(MessageFile).where(MessageFile.id == file_id)
        )
        file_obj = result.scalar_one_or_none()
        
        if file_obj:
            # Generate S3 URL
            file_obj.s3_url = await self.file_manager.get_file_url(file_obj.s3_key)
        
        return file_obj
    
    async def get_by_message(
        self, 
        db: AsyncSession, 
        message_id: int
    ) -> List[MessageFile]:
        """
        Get all files for a specific message
        
        Args:
            db: Database session
            message_id: Message ID
            
        Returns:
            List of MessageFile objects
        """
        result = await db.execute(
            select(MessageFile).where(MessageFile.message_id == message_id)
        )
        files = result.scalars().all()
        
        # Generate S3 URLs for all files
        for file_obj in files:
            file_obj.s3_url = await self.file_manager.get_file_url(file_obj.s3_key)
        
        return files
    
    async def get_by_messages(
        self, 
        db: AsyncSession, 
        message_ids: List[int]
    ) -> List[MessageFile]:
        """
        Get all files for multiple messages
        
        Args:
            db: Database session
            message_ids: List of message IDs
            
        Returns:
            List of MessageFile objects
        """
        if not message_ids:
            return []
            
        result = await db.execute(
            select(MessageFile).where(MessageFile.message_id.in_(message_ids))
        )
        files = result.scalars().all()
        
        # Generate S3 URLs for all files
        for file_obj in files:
            file_obj.s3_url = await self.file_manager.get_file_url(file_obj.s3_key)
        
        return files
    
    async def update(
        self, 
        db: AsyncSession, 
        db_obj: MessageFile, 
        obj_in: MessageFileUpdate
    ) -> MessageFile:
        """
        Update message file
        
        Args:
            db: Database session
            db_obj: Existing MessageFile object
            obj_in: Update data
            
        Returns:
            Updated MessageFile object
        """
        update_data = obj_in.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        await db.commit()
        await db.refresh(db_obj)
        
        # Generate S3 URL
        db_obj.s3_url = await self.file_manager.get_file_url(db_obj.s3_key)
        
        return db_obj
    
    async def remove(self, db: AsyncSession, file_id: int) -> bool:
        """
        Delete message file
        
        Args:
            db: Database session
            file_id: File ID
            
        Returns:
            True if file was deleted successfully
        """
        try:
            # Get file object
            file_obj = await self.get(db, file_id)
            if not file_obj:
                return False
            
            # Delete from S3
            s3_deleted = await self.file_manager.delete_message_file(file_obj.s3_key)
            
            # Delete from database
            await db.delete(file_obj)
            await db.commit()
            
            logger.info(f"Message file deleted successfully: {file_id}")
            return s3_deleted
            
        except Exception as e:
            logger.error(f"Failed to delete message file {file_id}: {e}")
            await db.rollback()
            return False
    
    async def remove_by_message(self, db: AsyncSession, message_id: int) -> int:
        """
        Delete all files for a specific message
        
        Args:
            db: Database session
            message_id: Message ID
            
        Returns:
            Number of files deleted
        """
        try:
            # Get all files for the message
            files = await self.get_by_message(db, message_id)
            
            deleted_count = 0
            for file_obj in files:
                # Delete from S3
                s3_deleted = await self.file_manager.delete_message_file(file_obj.s3_key)
                
                # Delete from database
                await db.delete(file_obj)
                
                if s3_deleted:
                    deleted_count += 1
            
            await db.commit()
            
            logger.info(f"Deleted {deleted_count} files for message {message_id}")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to delete files for message {message_id}: {e}")
            await db.rollback()
            return 0
    
    async def ensure_bucket_exists(self) -> bool:
        """Ensure S3 bucket exists"""
        return await self.file_manager.ensure_bucket_exists()
