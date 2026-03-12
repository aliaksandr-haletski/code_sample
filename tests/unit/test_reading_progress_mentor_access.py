import pytest
from httpx import AsyncClient
from server.core.postgres.setup_db import async_session
from server.user.mixins.user import UserCRUD
from server.book.enums.book_enums import HomeworkStatusEnum
from server.user.enums.user_enums import UserTypeEnum
from tests.conftest import (
    async_session, 
    generate_unique_email, 
    generate_unique_phone, 
    create_test_user_with_token
)


@pytest.mark.asyncio
async def test_mentor_can_access_student_reading_progress(async_api_client: AsyncClient, test_user_pair):
    """Test that mentor can access their student's reading progress"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create mentor-student relationship
    async with async_session() as session:
        from server.user.models.user import StudentMentor
        
        relationship = StudentMentor(
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            is_active=True
        )
        session.add(relationship)
        await session.commit()
    
    mentor_headers = mentor_data["headers"]
    
    # Create reading progress for student
    student_headers = student_data["headers"]
    progress_data = {
        "book_id": 1,  # Assuming book with ID 1 exists
        "is_completed": False,
        "notes": "Student reading progress"
    }
    
    progress_response = await async_api_client.post(
        "/api/v1/reading-progress/",
        headers=student_headers,
        json=progress_data
    )
    
    # If book doesn't exist, create a test book first
    if progress_response.status_code == 400 and "not found" in progress_response.json().get("detail", ""):
        # Create a test book
        book_data = {
            "name": "Test Book",
            "code": "test_book",
            "order": 1
        }
        
        book_response = await async_api_client.post(
            "/api/v1/books/",
            headers=mentor_headers,
            json=book_data
        )
        
        if book_response.status_code == 200:
            book_id = book_response.json()["id"]
            progress_data["book_id"] = book_id
            
            # Try creating progress again
            progress_response = await async_api_client.post(
                "/api/v1/reading-progress/",
                headers=student_headers,
                json=progress_data
            )
    
    # Test that mentor can access student's reading progress
    response = await async_api_client.get(
        f"/api/v1/reading-progress/student/{student_data['user'].id}/",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)


@pytest.mark.asyncio
async def test_mentor_cannot_access_non_student_reading_progress(async_api_client: AsyncClient, test_user_pair):
    """Test that mentor cannot access reading progress of users who are not their students"""
    mentor_data = test_user_pair["mentor"]
    
    # Create a third user who is not a student of the mentor
    async with async_session() as session:
        third_user_email = generate_unique_email("third_user")
        third_user_phone = generate_unique_phone()
        third_user, third_user_token = await create_test_user_with_token(
            session, third_user_email, third_user_phone, UserTypeEnum.user, "Third", "User"
        )
        third_user_headers = {"Authorization": f"Bearer {third_user_token}"}
    
    # Try to access third user's reading progress as mentor
    response = await async_api_client.get(
        f"/api/v1/reading-progress/student/{third_user.id}/",
        headers=mentor_data["headers"]
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]
    assert "not the mentor" in response.json()["detail"]


@pytest.mark.asyncio
async def test_student_cannot_access_other_student_reading_progress(async_api_client: AsyncClient, test_user_pair):
    """Test that student cannot access reading progress of other students"""
    student_data = test_user_pair["student"]
    
    # Create another student
    async with async_session() as session:
        another_student_email = generate_unique_email("another_student")
        another_student_phone = generate_unique_phone()
        another_student, another_student_token = await create_test_user_with_token(
            session, another_student_email, another_student_phone, UserTypeEnum.user, "Another", "Student"
        )
        another_student_headers = {"Authorization": f"Bearer {another_student_token}"}
    
    # Try to access another student's reading progress
    response = await async_api_client.get(
        f"/api/v1/reading-progress/student/{another_student.id}/",
        headers=student_data["headers"]
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]


@pytest.mark.asyncio
async def test_mentor_can_filter_student_reading_progress_by_book(async_api_client: AsyncClient, test_user_pair):
    """Test that mentor can filter student's reading progress by book ID"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create mentor-student relationship
    async with async_session() as session:
        from server.user.models.user import StudentMentor
        
        relationship = StudentMentor(
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            is_active=True
        )
        session.add(relationship)
        await session.commit()
    
    mentor_headers = mentor_data["headers"]
    
    # Test filtering by book_id
    response = await async_api_client.get(
        f"/api/v1/reading-progress/student/{student_data['user'].id}/?book_id=1",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)


@pytest.mark.asyncio
async def test_mentor_can_filter_student_reading_progress_by_completion(async_api_client: AsyncClient, test_user_pair):
    """Test that mentor can filter student's reading progress by completion status"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create mentor-student relationship
    async with async_session() as session:
        from server.user.models.user import StudentMentor
        
        relationship = StudentMentor(
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            is_active=True
        )
        session.add(relationship)
        await session.commit()
    
    mentor_headers = mentor_data["headers"]
    
    # Test filtering by completion status
    response = await async_api_client.get(
        f"/api/v1/reading-progress/student/{student_data['user'].id}/?is_completed=false",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)


@pytest.mark.asyncio
async def test_mentor_can_sort_student_reading_progress(async_api_client: AsyncClient, test_user_pair):
    """Test that mentor can sort student's reading progress by read_at timestamp"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create mentor-student relationship
    async with async_session() as session:
        from server.user.models.user import StudentMentor
        
        relationship = StudentMentor(
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            is_active=True
        )
        session.add(relationship)
        await session.commit()
    
    mentor_headers = mentor_data["headers"]
    
    # Test sorting by read_at
    response = await async_api_client.get(
        f"/api/v1/reading-progress/student/{student_data['user'].id}/?sort_by=read_at&sort_order=desc",
        headers=mentor_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert isinstance(data["items"], list)


@pytest.mark.asyncio
async def test_mentor_access_with_inactive_relationship(async_api_client: AsyncClient, test_user_pair):
    """Test that mentor cannot access student's reading progress if relationship is inactive"""
    mentor_data = test_user_pair["mentor"]
    student_data = test_user_pair["student"]
    
    # Create mentor-student relationship
    async with async_session() as session:
        from server.user.models.user import StudentMentor
        
        relationship = StudentMentor(
            student_id=student_data["user"].id,
            mentor_id=mentor_data["user"].id,
            is_active=True
        )
        session.add(relationship)
        await session.commit()
    
    mentor_headers = mentor_data["headers"]
    
    # Deactivate the mentor-student relationship
    async with async_session() as session:
        from server.user.models.user import StudentMentor
        from sqlalchemy import select, and_
        
        # Find the relationship
        relationship_query = select(StudentMentor).where(
            and_(
                StudentMentor.mentor_id == mentor_data["user"].id,
                StudentMentor.student_id == student_data["user"].id,
                StudentMentor.is_active == True
            )
        )
        relationship_result = await session.execute(relationship_query)
        relationship = relationship_result.scalar_one_or_none()
        
        if relationship:
            relationship.is_active = False
            await session.commit()
    
    # Try to access student's reading progress after deactivating relationship
    response = await async_api_client.get(
        f"/api/v1/reading-progress/student/{student_data['user'].id}/",
        headers=mentor_headers
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]
    assert "not active" in response.json()["detail"]


@pytest.mark.asyncio
async def test_mentor_access_nonexistent_student(async_api_client: AsyncClient, test_user_pair):
    """Test that mentor gets access denied when trying to access non-existent student's progress"""
    mentor_data = test_user_pair["mentor"]
    
    # Try to access non-existent student's reading progress
    response = await async_api_client.get(
        "/api/v1/reading-progress/student/99999/",
        headers=mentor_data["headers"]
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]
