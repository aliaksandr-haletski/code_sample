from typing import Optional, List, Any
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload

from server.user.models.user import SurveyResponse, SurveyQuestion, WeeklySurvey
from server.user.schemas.survey_response_schema import SurveyResponseCreate, SurveyResponseUpdate


class SurveyResponseService:
    """Service for managing SurveyResponse operations"""
    
    @staticmethod
    async def create_response(
        db: AsyncSession, 
        response_data: SurveyResponseCreate, 
        student_id: int
    ) -> SurveyResponse:
        """Create a new survey response"""
        
        # Validate that only one response type is filled
        response_types = [
            response_data.text_response is not None,
            response_data.numeric_response is not None,
            response_data.boolean_response is not None,
            response_data.json_response is not None
        ]
        
        if sum(response_types) > 1:
            raise ValueError("Only one response type should be filled")
        
        if sum(response_types) == 0:
            raise ValueError("At least one response type must be filled")
        
        # Create the response
        response = SurveyResponse(
            student_id=response_data.student_id,
            weekly_survey_id=response_data.weekly_survey_id,
            question_id=response_data.question_id,
            text_response=response_data.text_response,
            numeric_response=response_data.numeric_response,
            boolean_response=response_data.boolean_response,
            json_response=response_data.json_response
        )
        
        db.add(response)
        await db.commit()
        await db.refresh(response)
        
        return response
    
    @staticmethod
    async def get_by_id(db: AsyncSession, response_id: UUID) -> Optional[SurveyResponse]:
        """Get survey response by ID"""
        query = select(SurveyResponse).where(SurveyResponse.uid == response_id).options(
            selectinload(SurveyResponse.question),
            selectinload(SurveyResponse.student),
            selectinload(SurveyResponse.weekly_survey)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_question_and_student(
        db: AsyncSession, 
        question_id: int, 
        student_id: int
    ) -> Optional[SurveyResponse]:
        """Get response by question and student"""
        query = select(SurveyResponse).where(
            and_(
                SurveyResponse.question_id == question_id,
                SurveyResponse.student_id == student_id
            )
        ).options(
            selectinload(SurveyResponse.question),
            selectinload(SurveyResponse.student),
            selectinload(SurveyResponse.weekly_survey)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_weekly_survey(
        db: AsyncSession, 
        weekly_survey_id: int, 
        student_id: int
    ) -> List[SurveyResponse]:
        """Get all responses for a weekly survey by student"""
        query = select(SurveyResponse).where(
            and_(
                SurveyResponse.weekly_survey_id == weekly_survey_id,
                SurveyResponse.student_id == student_id
            )
        ).options(
            selectinload(SurveyResponse.question),
            selectinload(SurveyResponse.student),
            selectinload(SurveyResponse.weekly_survey)
        )
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def update_response(
        db: AsyncSession, 
        response_id: UUID, 
        response_data: SurveyResponseUpdate
    ) -> Optional[SurveyResponse]:
        """Update survey response"""
        response = await SurveyResponseService.get_by_id(db, response_id)
        if not response:
            return None
        
        # Update fields
        if response_data.text_response is not None:
            response.text_response = response_data.text_response
        if response_data.numeric_response is not None:
            response.numeric_response = response_data.numeric_response
        if response_data.boolean_response is not None:
            response.boolean_response = response_data.boolean_response
        if response_data.json_response is not None:
            response.json_response = response_data.json_response
        
        await db.commit()
        await db.refresh(response)
        return response
    
    @staticmethod
    async def delete_response(db: AsyncSession, response_id: UUID) -> bool:
        """Delete survey response"""
        response = await SurveyResponseService.get_by_id(db, response_id)
        if not response:
            return False
        
        await db.delete(response)
        await db.commit()
        return True
    
    @staticmethod
    async def submit_weekly_survey_responses(
        db: AsyncSession, 
        weekly_survey_id: int, 
        student_id: int, 
        responses: List[dict]
    ) -> List[SurveyResponse]:
        """Submit multiple responses for a weekly survey"""
        created_responses = []
        
        for response_data in responses:
            # Create response data
            response_create = SurveyResponseCreate(
                student_id=student_id,
                weekly_survey_id=weekly_survey_id,
                question_id=response_data["question_id"],
                text_response=response_data.get("text_response"),
                numeric_response=response_data.get("numeric_response"),
                boolean_response=response_data.get("boolean_response"),
                json_response=response_data.get("json_response")
            )
            
            # Create or update response
            existing_response = await SurveyResponseService.get_by_question_and_student(
                db, response_data["question_id"], student_id
            )
            
            if existing_response:
                # Update existing response
                response_update = SurveyResponseUpdate(
                    text_response=response_data.get("text_response"),
                    numeric_response=response_data.get("numeric_response"),
                    boolean_response=response_data.get("boolean_response"),
                    json_response=response_data.get("json_response")
                )
                updated_response = await SurveyResponseService.update_response(
                    db, existing_response.uid, response_update
                )
                created_responses.append(updated_response)
            else:
                # Create new response
                new_response = await SurveyResponseService.create_response(
                    db, response_create, student_id
                )
                created_responses.append(new_response)
        
        return created_responses
