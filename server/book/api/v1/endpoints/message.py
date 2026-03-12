from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Sequence, Union
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()
from server.book.models.book import Question
from server.book.schemas.message_schema import MessageCreate, MessageUpdate, MessageRead, MessageWithFiles, MessageMarkAsRead, MessageBulkMarkAsRead
from server.book.services.message_service import MessageService
from server.book.services.question_service import QuestionService
from server.book.services.homework_service import HomeworkService
from server.core.postgres.setup_db import get_session
from server.user.services import jwt_auth
from server.book.enums.sort_enums import SortOrderEnum
from uuid import UUID

router = APIRouter()


@router.get("/", response_model=Page[MessageWithFiles])
async def read_messages(
    question_id: int = None, 
    homework_id: int = None,
    from_user_id: int = None, 
    to_user_id: int = None,
    is_read: bool = None,
    sort_order: SortOrderEnum = SortOrderEnum.DESC,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    # Extract user info from JWT token
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    query_params = {
        "db": db,
        "sort_order": sort_order.value
    }

    if is_read is not None:
        query_params["is_read"] = is_read
    
    if question_id is not None:
        query_params["question_id"] = question_id
    
    if homework_id is not None:
        query_params["homework_id"] = homework_id

    if question_id is None and homework_id is None and from_user_id is None and to_user_id is None:
        raise HTTPException(status_code=400, detail="You must filter by question_id, homework_id, from_user_id, or to_user_id")

    if from_user_id is not None and to_user_id is not None:
        if from_user_id != current_user_id and to_user_id != current_user_id:
            raise HTTPException(status_code=403, detail="You are not allowed to access this message")
        else:
            query_params["from_user_id"] = from_user_id
            query_params["to_user_id"] = to_user_id
    elif from_user_id is None and to_user_id is not None:
        if to_user_id == current_user_id:
            query_params["to_user_id"] = to_user_id
        else:
            query_params["from_user_id"] = current_user_id
            query_params["to_user_id"] = to_user_id

    elif to_user_id is None and from_user_id is not None:
        if from_user_id == current_user_id:
            query_params["from_user_id"] = from_user_id
        else:
            query_params["to_user_id"] = current_user_id
            query_params["from_user_id"] = from_user_id

    messages = await MessageService.get_multi(**query_params)

    return paginate(messages)

@router.get("/{message_id}", response_model=MessageWithFiles)
async def read_message(
    message_id: Union[int, UUID], 
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    message = await MessageService.get(db, current_user_id, message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Users can only access messages they sent or received
    if message.from_user_id == current_user_id or message.to_user_id == current_user_id:
        return message
    
    raise HTTPException(status_code=403, detail="Access denied")

@router.post("/", response_model=MessageWithFiles)
async def create_message(
    message_in: MessageCreate, 
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    # Set the current user as the sender, ignore from_user_id from request
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None
    message_data = message_in.model_dump()
    # Always set from_user_id to current user, ignore any value from request
    message_data["from_user_id"] = current_user_id

    if message_data.get("to_user_id") is None:
        raise HTTPException(status_code=400, detail="You must set to_user_id when creating a message")
    
    # Check if message is for question or homework
    question_id = message_data.get("question_id")
    homework_id = message_data.get("homework_id")
    
    if question_id is None and homework_id is None:
        raise HTTPException(status_code=400, detail="You must set either question_id or homework_id when creating a message")
    
    if question_id is not None and homework_id is not None:
        raise HTTPException(status_code=400, detail="You cannot set both question_id and homework_id")

    # Validate question access if message is for question
    if question_id is not None:
        from server.book.services.question_service import QuestionService
        question = await QuestionService.get(db, current_user_id=current_user_id, question_id=question_id)
        if not question:
            raise HTTPException(status_code=400, detail="Question not found or you don't have access to it")

    # Validate homework access if message is for homework
    if homework_id is not None:
        from server.book.services.homework_service import HomeworkService
        homework = await HomeworkService.get(db, homework_id)
        if not homework:
            raise HTTPException(status_code=400, detail="Homework not found")
        
        # Check if current user is either mentor or student in this homework
        if homework.mentor_id != current_user_id and homework.student_id != current_user_id:
            raise HTTPException(
                status_code=403, 
                detail="Access denied. You must be either the mentor or student assigned to this homework"
            )

    # Validate that the recipient user exists
    from server.user.mixins.user import UserCRUD
    recipient_user = await UserCRUD.get_first_by_filter(filters={"id": message_data.get("to_user_id")}, session=db)
    if not recipient_user:
        raise HTTPException(status_code=400, detail="Recipient user not found")

    # Create message
    message = await MessageService.create(db, MessageCreate(**message_data))
    
    # Add user activity for creating message
    from server.user.services.user_activity_service import UserActivityService
    await UserActivityService.add_activity(
        db=db,
        user_id=current_user_id,
        is_active=True
    )
    
    return message

@router.put("/{message_id}", response_model=MessageWithFiles)
async def update_message(
    message_id: Union[int, UUID], 
    message_in: MessageUpdate, 
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    message = await MessageService.get(db, current_user_id, message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Only the sender can update the message
    if message.from_user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Only the sender can update the message")
    
    return await MessageService.update(db, message, message_in)

@router.patch("/{message_id}/mark_as_read", response_model=MessageWithFiles)
async def mark_message_as_read(
    message_id: Union[int, UUID], 
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Mark message as read - only the recipient can mark message as read"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    message = await MessageService.get(db, current_user_id, message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Only the recipient can mark message as read
    if message.to_user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Only the recipient can mark message as read")
    
    # Check if message is already read
    if message.is_read:
        return message
    
    return await MessageService.mark_as_read(db, message)

@router.post("/bulk-mark-as-read")
async def bulk_mark_messages_as_read(
    bulk_request: MessageBulkMarkAsRead,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Bulk mark multiple messages as read - only the recipient can mark messages as read"""
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    if not bulk_request.ids:
        raise HTTPException(status_code=400, detail="No message IDs provided")
    
    # Limit the number of messages to prevent abuse
    if len(bulk_request.ids) > 100:
        raise HTTPException(status_code=400, detail="Too many message IDs. Maximum 100 messages per request.")
    
    result = await MessageService.bulk_mark_as_read(
        db, 
        bulk_request.ids, 
        current_user_id
    )
    
    return result

@router.delete("/{message_id}", response_model=MessageWithFiles)
async def delete_message(
    message_id: Union[int, UUID], 
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    current_user = user_permissions.get("user")
    current_user_id = current_user.id if current_user else None

    message = await MessageService.get(db, current_user_id, message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Only  sender can delete the message
    if message.from_user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Only the sender can delete the message")
    
    return await MessageService.remove(db, message_id)

add_pagination(router)
