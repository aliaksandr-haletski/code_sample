from typing import Optional, List, Sequence
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload

from server.user.models.user import WeeklySurvey, SurveyQuestionTemplate, SurveyQuestion, User
from server.user.schemas.weekly_survey_schema import WeeklySurveyCreate, WeeklySurveyUpdate


class WeeklySurveyService:
    """Service for WeeklySurvey operations"""
    
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        user_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Sequence[WeeklySurvey]:
        """Get multiple weekly surveys with optional filtering"""
        query = select(WeeklySurvey).options(selectinload(WeeklySurvey.user))
        
        conditions = []
        
        if user_id is not None:
            conditions.append(WeeklySurvey.user_id == user_id)
        
        if date_from is not None:
            conditions.append(WeeklySurvey.week_start_date >= date_from)
        
        if date_to is not None:
            conditions.append(WeeklySurvey.week_start_date <= date_to)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(WeeklySurvey.week_start_date.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def get_by_id(db: AsyncSession, survey_id: int) -> Optional[WeeklySurvey]:
        """Get weekly survey by ID with all relationships loaded"""
        query = select(WeeklySurvey).options(
            selectinload(WeeklySurvey.user),
            selectinload(WeeklySurvey.questions),
            selectinload(WeeklySurvey.responses)
        ).where(WeeklySurvey.id == survey_id)
        
        result = await db.execute(query)
        survey = result.scalar_one_or_none()
        
        if survey:
            # Load previous week survey
            await WeeklySurveyService._load_previous_survey(db, survey)
        
        return survey
    
    @staticmethod
    async def _load_previous_survey(db: AsyncSession, survey: WeeklySurvey) -> None:
        """Load previous week survey for the given survey"""
        previous_query = select(WeeklySurvey).where(
            and_(
                WeeklySurvey.user_id == survey.user_id,
                WeeklySurvey.week_start_date < survey.week_start_date
            )
        ).order_by(WeeklySurvey.week_start_date.desc()).limit(1)
        
        previous_result = await db.execute(previous_query)
        previous_survey = previous_result.scalar_one_or_none()
        
        # Set the previous survey as an attribute
        survey._previous_week_survey = previous_survey
    
    @staticmethod
    async def get_by_user_and_week(db: AsyncSession, user_id: int, week_start_date: datetime) -> Optional[WeeklySurvey]:
        """Get weekly survey by user ID and week start date"""
        query = select(WeeklySurvey).where(
            and_(
                WeeklySurvey.user_id == user_id,
                WeeklySurvey.week_start_date == week_start_date
            )
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_last_survey_for_user(db: AsyncSession, user_id: int) -> Optional[WeeklySurvey]:
        """Get the most recent survey for a user"""
        query = select(WeeklySurvey).where(
            WeeklySurvey.user_id == user_id
        ).order_by(WeeklySurvey.week_start_date.desc()).limit(1)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create_weekly_survey(db: AsyncSession, survey_data: WeeklySurveyCreate, user_id: int) -> WeeklySurvey:
        """Create new weekly survey with questions from templates"""
        # Create the survey
        survey_dict = survey_data.model_dump()
        survey_dict['user_id'] = user_id
        survey = WeeklySurvey(**survey_dict)
        db.add(survey)
        await db.flush()  # Flush to get the survey ID
        
        # Get active question templates
        templates_query = select(SurveyQuestionTemplate).where(
            SurveyQuestionTemplate.is_active == True
        ).order_by(SurveyQuestionTemplate.order)
        
        templates_result = await db.execute(templates_query)
        templates = templates_result.scalars().all()
        
        # Create questions from templates
        for template in templates:
            question = SurveyQuestion(
                weekly_survey_id=survey.id,
                template_id=template.id,
                title=template.title,
                question_type=template.question_type,
                order=template.order,
                is_required=template.is_required,
                options=template.options
            )
            db.add(question)
        
        await db.commit()
        await db.refresh(survey)
        
        # Return survey with loaded relationships
        return await WeeklySurveyService.get_by_id(db, survey.id)
    
    @staticmethod
    async def update_weekly_survey(db: AsyncSession, survey_id: int, survey_data: WeeklySurveyUpdate) -> Optional[WeeklySurvey]:
        """Update weekly survey"""
        survey = await WeeklySurveyService.get_by_id(db, survey_id)
        if not survey:
            return None
        
        update_data = survey_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(survey, field, value)
        
        await db.commit()
        await db.refresh(survey)
        return survey
    
    @staticmethod
    async def delete_weekly_survey(db: AsyncSession, survey_id: int) -> bool:
        """Delete weekly survey (cascade will delete questions and responses)"""
        survey = await WeeklySurveyService.get_by_id(db, survey_id)
        if not survey:
            return False
        
        await db.delete(survey)
        await db.commit()
        return True
    
    @staticmethod
    async def get_user_surveys(
        db: AsyncSession,
        user_id: int,
        limit: int = 10,
        offset: int = 0
    ) -> List[WeeklySurvey]:
        """Get user's weekly surveys with pagination"""
        query = select(WeeklySurvey).where(
            WeeklySurvey.user_id == user_id
        ).order_by(WeeklySurvey.week_start_date.desc()).offset(offset).limit(limit)
        
        result = await db.execute(query)
        surveys = result.scalars().all()
        
        # Load previous surveys for each survey
        for survey in surveys:
            await WeeklySurveyService._load_previous_survey(db, survey)
        
        return surveys
    
    @staticmethod
    async def mark_survey_submitted(db: AsyncSession, survey_id: int) -> Optional[WeeklySurvey]:
        """Mark survey as submitted by setting submitted_at timestamp"""
        survey = await WeeklySurveyService.get_by_id(db, survey_id)
        if not survey:
            return None
        
        survey.submitted_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(survey)
        return survey
    
    @staticmethod
    async def validate_mentor_student_relationship(db: AsyncSession, mentor_id: int, student_id: int) -> bool:
        """Validate that mentor is actually mentoring the student"""
        from server.user.models.user import StudentMentor
        from sqlalchemy import select, and_
        
        query = select(StudentMentor).where(
            and_(
                StudentMentor.mentor_id == mentor_id,
                StudentMentor.student_id == student_id,
                StudentMentor.is_active == True
            )
        )
        
        result = await db.execute(query)
        relationship = result.scalar_one_or_none()
        
        return relationship is not None
    
    @staticmethod
    async def delete_weekly_survey(db: AsyncSession, survey_id: int) -> bool:
        """Delete weekly survey (cascade will delete questions and responses)"""
        survey = await WeeklySurveyService.get_by_id(db, survey_id)
        if not survey:
            return False
        
        await db.delete(survey)
        await db.commit()
        return True

    @staticmethod
    async def get_current_week_survey(
        db: AsyncSession, 
        user_id: int,
        target_date: Optional[datetime] = None
    ) -> Optional[WeeklySurvey]:
        """Get or create weekly survey based on last survey date (not calendar week)"""
        if target_date is None:
            target_date = datetime.now(timezone.utc)
        
        # Get the most recent survey for this user
        last_survey = await WeeklySurveyService.get_last_survey_for_user(db, user_id)
        
        if not last_survey:
            # No previous surveys - create first one
            survey_data = WeeklySurveyCreate(week_start_date=target_date, user_id=user_id)
            created_survey = await WeeklySurveyService.create_weekly_survey(db, survey_data, user_id)
            # Return with loaded relationships
            return await WeeklySurveyService.get_by_id(db, created_survey.id)
        
        # Check if more than 6 days have passed since last survey
        # If last survey was not submitted, consider it as 0 days
        if last_survey.submitted_at is None:
            days_since_last = 0
        else:
            days_since_last = (target_date - last_survey.submitted_at).days
        
        if days_since_last > 6:
            # More than 6 days passed - create new survey
            survey_data = WeeklySurveyCreate(week_start_date=target_date, user_id=user_id)
            created_survey = await WeeklySurveyService.create_weekly_survey(db, survey_data, user_id)
            # Return with loaded relationships
            return await WeeklySurveyService.get_by_id(db, created_survey.id)
        else:
            # Less than 6 days - return existing survey with loaded relationships
            return await WeeklySurveyService.get_by_id(db, last_survey.id)