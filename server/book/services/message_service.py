import logging
from server.book.models.book import Message
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.message_schema import MessageCreate, MessageUpdate
from typing import Optional, Sequence, Union, List
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import desc
from uuid import UUID
from server.book.services.message_file_service import MessageFileService

logger = logging.getLogger(__name__)


class MessageService:
    @staticmethod
    async def get(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        message_id: Optional[Union[int, UUID]] = None
    ) -> Optional[Message]:
        query = select(Message).options(
            selectinload(Message.question),
            selectinload(Message.homework),
            selectinload(Message.from_user),
            selectinload(Message.to_user),
            selectinload(Message.files)
        )
        if current_user_id is not None:
            query = query.where((Message.from_user_id == current_user_id)|(Message.to_user_id == current_user_id))

        if isinstance(message_id, UUID):
            result = await db.execute(
                query.where(Message.uid == message_id)
            )
        else:
            result = await db.execute(
                query.where(Message.id == message_id)
            )
        message = result.scalars().first()
        
        # Generate S3 URLs for files if message exists
        if message and message.files:
            file_service = MessageFileService()
            for file_obj in message.files:
                try:
                    file_obj.s3_url = await file_service.file_manager.get_file_url(file_obj.s3_key)
                except Exception as e:
                    logger.error(f"Failed to generate URL for file {file_obj.id}: {e}")
                    file_obj.s3_url = None
        
        return message

    @staticmethod
    async def get_multi(
        db: AsyncSession, 
        question_id: Optional[int] = None,
        homework_id: Optional[int] = None,
        from_user_id: Optional[int] = None,
        to_user_id: Optional[int] = None,
        is_read: Optional[bool] = None,
        sort_order: str = "desc"
    ) -> Sequence[Message]:
        query = select(Message).options(
            selectinload(Message.question),
            selectinload(Message.homework),
            selectinload(Message.from_user),
            selectinload(Message.to_user),
            selectinload(Message.files)
        )
        
        if question_id is not None:
            query = query.where(Message.question_id == question_id)
        if homework_id is not None:
            query = query.where(Message.homework_id == homework_id)
        if from_user_id is not None:
            query = query.where(Message.from_user_id == from_user_id)
        if to_user_id is not None:
            query = query.where(Message.to_user_id == to_user_id)
        if is_read is not None:
            query = query.where(Message.is_read == is_read)
            
        # Apply sorting by creation date
        if sort_order == "asc":
            query = query.order_by(Message.created_at)
        elif sort_order == "desc":
            query = query.order_by(desc(Message.created_at))
        else:
            # Default sorting by creation date (newest first)
            query = query.order_by(desc(Message.created_at))
            
        result = await db.execute(query)
        messages = result.scalars().all()
        
        # Generate S3 URLs for files
        file_service = MessageFileService()
        for message in messages:
            if message.files:
                for file_obj in message.files:
                    try:
                        file_obj.s3_url = await file_service.file_manager.get_file_url(file_obj.s3_key)
                    except Exception as e:
                        logger.error(f"Failed to generate URL for file {file_obj.id}: {e}")
                        file_obj.s3_url = None
        
        return messages

    @staticmethod
    async def create(db: AsyncSession, obj_in: MessageCreate) -> Message:
        data = obj_in.model_dump()
        db_obj = Message(**data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        
        # Load related data and generate S3 URLs for files
        await db.refresh(db_obj, ['files'])
        if db_obj.files:
            file_service = MessageFileService()
            for file_obj in db_obj.files:
                try:
                    file_obj.s3_url = await file_service.file_manager.get_file_url(file_obj.s3_key)
                except Exception as e:
                    logger.error(f"Failed to generate URL for file {file_obj.id}: {e}")
                    file_obj.s3_url = None
        
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Message, obj_in: MessageUpdate) -> Message:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        
        # Load related data and generate S3 URLs for files
        await db.refresh(db_obj, ['files'])
        if db_obj.files:
            file_service = MessageFileService()
            for file_obj in db_obj.files:
                try:
                    file_obj.s3_url = await file_service.file_manager.get_file_url(file_obj.s3_key)
                except Exception as e:
                    logger.error(f"Failed to generate URL for file {file_obj.id}: {e}")
                    file_obj.s3_url = None
        
        return db_obj

    @staticmethod
    async def mark_as_read(db: AsyncSession, message: Message) -> Message:
        """Mark message as read"""
        message.is_read = True
        await db.commit()
        await db.refresh(message)
        
        # Load related data and generate S3 URLs for files
        await db.refresh(message, ['files'])
        if message.files:
            file_service = MessageFileService()
            for file_obj in message.files:
                try:
                    file_obj.s3_url = await file_service.file_manager.get_file_url(file_obj.s3_key)
                except Exception as e:
                    logger.error(f"Failed to generate URL for file {file_obj.id}: {e}")
                    file_obj.s3_url = None
        
        return message

    @staticmethod
    async def bulk_mark_as_read(
        db: AsyncSession, 
        message_ids: List[Union[int, UUID]], 
        current_user_id: int
    ) -> dict:
        """Mark multiple messages as read for the current user"""
        if not message_ids:
            return {
                "message": "No message IDs provided",
                "processed_count": 0,
                "updated_count": 0,
                "skipped_count": 0
            }
        
        # Get all messages by IDs
        from sqlalchemy import or_
        id_conditions = []
        for msg_id in message_ids:
            if isinstance(msg_id, UUID):
                id_conditions.append(Message.uid == msg_id)
            else:
                id_conditions.append(Message.id == msg_id)
        
        result = await db.execute(
            select(Message).where(or_(*id_conditions))
        )
        messages = result.scalars().all()
        
        processed_count = len(messages)
        updated_count = 0
        skipped_count = 0
        
        # Filter and update messages
        for message in messages:
            # Only mark messages that are sent TO the current user and are unread
            if (message.to_user_id == current_user_id and 
                message.from_user_id != current_user_id and 
                not message.is_read):
                message.is_read = True
                updated_count += 1
            else:
                skipped_count += 1
        
        await db.commit()
        
        return {
            "message": f"Bulk mark as read completed",
            "processed_count": processed_count,
            "updated_count": updated_count,
            "skipped_count": skipped_count
        }

    @staticmethod
    async def remove(db: AsyncSession, message_id: Union[int, UUID]) -> Optional[Message]:
        if isinstance(message_id, UUID):
            result = await db.execute(select(Message).where(Message.uid == message_id))
        else:
            result = await db.execute(select(Message).where(Message.id == message_id))
        obj = result.scalars().first()
        if obj:
            # Delete associated files
            file_service = MessageFileService()
            await file_service.remove_by_message(db, obj.id)
            
            await db.delete(obj)
            await db.commit()
        return obj