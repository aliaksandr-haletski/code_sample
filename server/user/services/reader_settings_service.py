import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional

from server.user.models.user import ReaderSettings
from server.user.schemas.user_schema import ReaderSettingsCreate, ReaderSettingsUpdate, ReaderSettingsRead

logger = logging.getLogger(__name__)


class ReaderSettingsService:
    @staticmethod
    async def get_user_settings(db: AsyncSession, user_id: int) -> Optional[ReaderSettings]:
        """Get reader settings for a specific user"""
        result = await db.execute(
            select(ReaderSettings).where(ReaderSettings.user_id == user_id)
        )
        return result.scalars().first()
    
    @staticmethod
    async def create_user_settings(db: AsyncSession, user_id: int, settings_data: ReaderSettingsCreate) -> ReaderSettings:
        """Create reader settings for a user"""
        # Check if settings already exist
        existing_settings = await ReaderSettingsService.get_user_settings(db, user_id)
        if existing_settings:
            raise ValueError(f"Reader settings already exist for user {user_id}")
        
        # Create new settings
        settings = ReaderSettings(
            user_id=user_id,
            font_size=settings_data.font_size,
            font_weight=settings_data.font_weight
        )
        
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
        
        logger.info(f"Created reader settings for user {user_id}")
        return settings
    
    @staticmethod
    async def update_user_settings(db: AsyncSession, user_id: int, settings_data: ReaderSettingsUpdate) -> Optional[ReaderSettings]:
        """Update reader settings for a user"""
        settings = await ReaderSettingsService.get_user_settings(db, user_id)
        if not settings:
            # Create default settings if they don't exist
            return await ReaderSettingsService.create_user_settings(
                db, 
                user_id, 
                ReaderSettingsCreate(
                    font_size=settings_data.font_size or 16,
                    font_weight=settings_data.font_weight or "normal"
                )
            )
        
        # Update existing settings
        update_data = settings_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(settings, field, value)
        
        await db.commit()
        await db.refresh(settings)
        
        logger.info(f"Updated reader settings for user {user_id}")
        return settings
    
    @staticmethod
    async def get_or_create_default_settings(db: AsyncSession, user_id: int) -> ReaderSettings:
        """Get user settings or create default ones if they don't exist"""
        settings = await ReaderSettingsService.get_user_settings(db, user_id)
        if not settings:
            settings = await ReaderSettingsService.create_user_settings(
                db,
                user_id,
                ReaderSettingsCreate()  # Use default values
            )
            logger.info(f"Created default reader settings for user {user_id}")
        
        return settings
    
    @staticmethod
    async def delete_user_settings(db: AsyncSession, user_id: int) -> bool:
        """Delete reader settings for a user"""
        settings = await ReaderSettingsService.get_user_settings(db, user_id)
        if not settings:
            return False
        
        await db.delete(settings)
        await db.commit()
        
        logger.info(f"Deleted reader settings for user {user_id}")
        return True
