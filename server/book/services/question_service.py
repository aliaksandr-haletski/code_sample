from operator import or_
from server.book.models.book import Question, Message
from sqlalchemy.ext.asyncio import AsyncSession
from server.book.schemas.question_schema import QuestionCreate, QuestionUpdate
from typing import Optional, Sequence, Union, List
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from sqlalchemy import desc, and_, case
from uuid import UUID
from server.book.enums.book_enums import QuestionStatusEnum
from fastapi_pagination import paginate, Page

from server.user.models.user import StudentMentor


class QuestionService:
    @staticmethod
    async def get(
        db: AsyncSession, 
        current_user_id: Optional[int] = None,
        question_id: Optional[Union[int, UUID]] = None
    ) -> Optional[Question]:
        query = select(Question).options(
            selectinload(Question.verse),
            selectinload(Question.student),
            selectinload(Question.mentor),
            selectinload(Question.messages)
        )
        if current_user_id is not None:
            query = query.where((Question.student_id == current_user_id)|(Question.mentor_id == current_user_id))

        if isinstance(question_id, UUID):
            result = await db.execute(
                query.where(Question.uid == question_id)
            )
        else:
            result = await db.execute(
                query.where(Question.id == question_id)
            )

        return result.scalars().first()

    @staticmethod
    async def get_multi(
        db: AsyncSession,
        current_user_id: Optional[int] = None,
        verse_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        student_id: Optional[int] = None,
        mentor_id: Optional[int] = None,
        status: Optional[str] = None,
        is_archived: Optional[bool] = None,
        is_active_student_mentor: Optional[bool] = None,
        ids: Optional[List[int]] = None,
        sort_order: str = "desc"
    ) -> Sequence[Question]:
        query = select(Question).options(
            selectinload(Question.verse),
            selectinload(Question.student),
            selectinload(Question.mentor),
            selectinload(Question.messages)
        )
        if current_user_id is not None:
            query = query.where((Question.student_id == current_user_id)|(Question.mentor_id == current_user_id))

        if verse_id is not None:
            query = query.where(Question.verse_id == verse_id)
        if chapter_id is not None:
            # Filter questions by chapter_id through verse relationship
            from server.book.models.book import Verse
            query = query.join(Question.verse).where(Verse.chapter_id == chapter_id)
        if student_id is not None:
            query = query.where(Question.student_id == student_id)
        if mentor_id is not None:
            query = query.where(Question.mentor_id == mentor_id)
        if status is not None:
            query = query.where(Question.status == status)
        if is_archived is not None:
            query = query.where(Question.is_archived == is_archived)
        if is_active_student_mentor is not None:
            # current user is active student or mentor
            query = query.where(
                or_(
                    Question.student_id.in_(select(StudentMentor.student_id).where(StudentMentor.is_active == is_active_student_mentor)),
                    Question.mentor_id.in_(select(StudentMentor.mentor_id).where(StudentMentor.is_active == is_active_student_mentor))
                )
            )
        if ids is not None:
            query = query.where(Question.id.in_(ids))
            
        # Apply sorting by creation date
        if sort_order == "asc":
            query = query.order_by(case((Question.is_archived == True, 1), else_=0), Question.created_at)
        elif sort_order == "desc":
            query = query.order_by(case((Question.is_archived == True, 1), else_=0), desc(Question.created_at))
        else:
            # Default sorting by creation date (newest first)
            query = query.order_by(case((Question.is_archived == True, 1), else_=0), desc(Question.created_at))
            
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def create(db: AsyncSession, obj_in: QuestionCreate) -> Question:
        data = obj_in.model_dump()
        db_obj = Question(**data)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def update(db: AsyncSession, db_obj: Question, obj_in: QuestionUpdate) -> Question:
        for field, value in obj_in.model_dump(exclude_unset=True).items():
            setattr(db_obj, field, value)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    @staticmethod
    async def remove(db: AsyncSession, question_id: Union[int, UUID]) -> Optional[Question]:
        if isinstance(question_id, UUID):
            result = await db.execute(
                select(Question)
                .options(selectinload(Question.messages))
                .where(Question.uid == question_id)
            )
        else:
            result = await db.execute(
                select(Question)
                .options(selectinload(Question.messages))
                .where(Question.id == question_id)
            )
        obj = result.scalars().first()
        if obj:
            await db.delete(obj)
            await db.commit()
        return obj

    @staticmethod
    async def calculate_unread_messages_count(
        db: AsyncSession,
        question_id: int,
        user_id: int
    ) -> int:
        """Calculate number of unread messages for a specific question and user.
        Counts all unread messages sent TO the user, including self-sent messages.
        """
        query = select(Message).where(
            and_(
                Message.question_id == question_id,
                Message.to_user_id == user_id,  # Messages sent TO the user
                Message.is_read == False
            )
        )
        result = await db.execute(query)
        messages = result.scalars().all()
        return len(messages)

    @staticmethod
    async def get_questions_with_unread_counts(
        db: AsyncSession,
        current_user_id: int,
        verse_id: Optional[int] = None,
        chapter_id: Optional[int] = None,
        student_id: Optional[int] = None,
        mentor_id: Optional[int] = None,
        status: Optional[str] = None,
        is_archived: Optional[bool] = None,
        is_active_student_mentor: Optional[bool] = None,
        has_unread_messages: Optional[bool] = None,
        ids: Optional[List[int]] = None,
        sort_order: str = "desc"
    ) -> Sequence[Question]:
        """Get questions with calculated unread messages count for the current user"""
        questions = await QuestionService.get_multi(
            db=db,
            current_user_id=current_user_id,
            verse_id=verse_id,
            chapter_id=chapter_id,
            student_id=student_id,
            mentor_id=mentor_id,
            status=status,
            is_archived=is_archived,
            is_active_student_mentor=is_active_student_mentor,
            ids=ids,
            sort_order=sort_order
        )
        
        # Calculate unread messages count for each question
        filtered_questions = []
        for question in questions:
            unread_count = await QuestionService.calculate_unread_messages_count(
                db, question.id, current_user_id
            )
            question._unread_messages_count = unread_count
            
            # Apply filter for unread messages if specified
            if has_unread_messages is not None:
                if has_unread_messages and unread_count > 0:
                    filtered_questions.append(question)
                elif not has_unread_messages and unread_count == 0:
                    filtered_questions.append(question)
            else:
                filtered_questions.append(question)
        
        return filtered_questions
