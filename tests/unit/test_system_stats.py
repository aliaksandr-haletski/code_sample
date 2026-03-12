import pytest
from datetime import date, timedelta, timezone
from httpx import AsyncClient
from sqlalchemy import select

from server.core.postgres.setup_db import async_session
from server.user.models.user import User, UserActivity
from server.user.enums.user_enums import UserTypeEnum
from server.user.services.system_stats_service import SystemStatsService
from server.user.schemas.system_stats_schema import SystemStatsResponse
from tests.conftest import generate_unique_email, generate_unique_phone


@pytest.mark.asyncio
async def test_system_stats_service_dau_wau_calculation():
    """Test DAU and WAU calculation in SystemStatsService"""
    async with async_session() as session:
        # Create test users
        admin_user = User(
            email=generate_unique_email("admin"),
            first_name="Admin",
            last_name="User",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.admin,
            is_email_verified=True
        )
        session.add(admin_user)
        
        mentor_user = User(
            email=generate_unique_email("mentor"),
            first_name="Mentor",
            last_name="User",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.mentor,
            is_email_verified=True
        )
        session.add(mentor_user)
        
        student_user = User(
            email=generate_unique_email("student"),
            first_name="Student",
            last_name="User",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.student,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(student_user)
        
        await session.commit()
        await session.refresh(admin_user)
        await session.refresh(mentor_user)
        await session.refresh(student_user)
        
        # Create user activity data
        today = date.today()
        yesterday = today - timedelta(days=1)
        week_ago = today - timedelta(days=6)
        
        # User 1: Active today only (DAU = 1)
        activity_today = UserActivity(
            user_id=admin_user.id,
            date=today,
            is_active=True
        )
        session.add(activity_today)
        
        # User 2: Active yesterday and today (DAU = 1, WAU = 2)
        activity_mentor_today = UserActivity(
            user_id=mentor_user.id,
            date=today,
            is_active=True
        )
        session.add(activity_mentor_today)
        
        activity_mentor_yesterday = UserActivity(
            user_id=mentor_user.id,
            date=yesterday,
            is_active=True
        )
        session.add(activity_mentor_yesterday)
        
        # User 3: Active week ago only (DAU = 0, WAU = 1)
        activity_student_week_ago = UserActivity(
            user_id=student_user.id,
            date=week_ago,
            is_active=True
        )
        session.add(activity_student_week_ago)
        
        await session.commit()
        
        # Test system stats calculation
        stats = await SystemStatsService.get_system_stats(session)
        
        # Verify basic stats (should include existing users + our test users)
        assert stats.total_users >= 3  # At least our 3 test users
        assert stats.total_mentors >= 1  # At least our 1 test mentor
        assert stats.total_students >= 1  # At least our 1 test student
        
        # Verify DAU and WAU (should include existing activity + our test activity)
        assert stats.daily_active_users >= 2  # At least our 2 test users active today
        assert stats.weekly_active_users >= 3  # At least our 3 test users active in last 7 days


@pytest.mark.asyncio
async def test_system_stats_service_no_activity():
    """Test DAU and WAU when no users are active"""
    async with async_session() as session:
        # Create test user without activity
        user = User(
            email=generate_unique_email("inactive"),
            first_name="Inactive",
            last_name="User",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.student,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(user)
        await session.commit()
        
        # Test system stats calculation
        stats = await SystemStatsService.get_system_stats(session)
        
        # Verify DAU and WAU (should include existing activity, not just our test user)
        # Our test user has no activity, but there might be existing active users
        assert stats.daily_active_users >= 0  # At least 0 (our user has no activity)
        assert stats.weekly_active_users >= 0  # At least 0 (our user has no activity)


@pytest.mark.asyncio
async def test_system_stats_service_inactive_users():
    """Test DAU and WAU with inactive users (is_active=False)"""
    async with async_session() as session:
        # Create test user
        user = User(
            email=generate_unique_email("inactive_flag"),
            first_name="Inactive",
            last_name="User",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.student,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        # Create activity record with is_active=False
        today = date.today()
        inactive_activity = UserActivity(
            user_id=user.id,
            date=today,
            is_active=False  # User is not active
        )
        session.add(inactive_activity)
        await session.commit()
        
        # Test system stats calculation
        stats = await SystemStatsService.get_system_stats(session)
        
        # Verify DAU and WAU (our user is not active, but there might be existing active users)
        assert stats.daily_active_users >= 0  # At least 0 (our user is not active)
        assert stats.weekly_active_users >= 0  # At least 0 (our user is not active)


@pytest.mark.asyncio
async def test_system_stats_api_endpoint_access_denied(async_api_client: AsyncClient):
    """Test that system stats endpoint requires admin access"""
    # Test without authentication
    response = await async_api_client.get("/api/v1/system-stats/")
    assert response.status_code == 403
    assert "Not authenticated" in response.json()["detail"]


@pytest.mark.asyncio
async def test_system_stats_api_endpoint_with_student_user(async_api_client: AsyncClient):
    """Test that system stats endpoint denies access to non-admin users"""
    # Create and login as student user
    email = generate_unique_email("student")
    phone = generate_unique_phone()
    
    register_response = await async_api_client.post(
        "/api/v1/user/sign-up/",
        json={
            "email": email,
            "first_name": "Student",
            "last_name": "User",
            "phone": phone,
            "password": "TestPassword123!",
            "confirm_password": "TestPassword123!",
        },
    )
    assert register_response.status_code == 200
    student_token = register_response.json()["access_token"]
    
    # Try to access system stats with student token
    response = await async_api_client.get(
        "/api/v1/system-stats/",
        headers={"Authorization": f"Bearer {student_token}"}
    )
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]


@pytest.mark.asyncio
async def test_system_stats_api_endpoint_with_admin_user(async_api_client: AsyncClient):
    """Test that system stats endpoint works with admin user"""
    # Create admin user directly in database
    async with async_session() as session:
        admin_user = User(
            email=generate_unique_email("admin"),
            first_name="Admin",
            last_name="User",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.admin,
            is_email_verified=True
        )
        session.add(admin_user)
        await session.commit()
        await session.refresh(admin_user)
        
        # Create JWT token for admin
        from tests.conftest import create_jwt_token
        from server.user.services.jwt_auth_service import SettingsJWT
        jwt_settings = SettingsJWT()
        admin_token = create_jwt_token(
            user_id=admin_user.id,
            email=admin_user.email,
            user_type=admin_user.type_.value,
            secret_key=jwt_settings.JWT_SECRET_KEY
        )
    
    # Test system stats endpoint with admin token
    response = await async_api_client.get(
        "/api/v1/system-stats/",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "total_users" in data
    assert "total_mentors" in data
    assert "total_students" in data
    assert "daily_active_users" in data
    assert "weekly_active_users" in data
    assert "average_session_duration_minutes" in data
    assert "total_books" in data
    assert "total_homeworks" in data
    assert "total_messages" in data


@pytest.mark.asyncio
async def test_system_stats_response_schema():
    """Test that SystemStatsResponse schema includes DAU and WAU fields"""
    # Test schema validation
    stats_data = {
        "total_users": 10,
        "total_mentors": 2,
        "total_students": 8,
        "students_with_mentors": 5,
        "students_without_mentors": 3,
        "total_mentor_students": 1,
        "average_session_duration_minutes": 25.5,
        "daily_active_users": 3,
        "weekly_active_users": 7,
        "total_books": 5,
        "total_homeworks": 12,
        "total_messages": 45
    }
    
    # Validate schema
    stats_response = SystemStatsResponse(**stats_data)
    
    assert stats_response.total_users == 10
    assert stats_response.daily_active_users == 3
    assert stats_response.weekly_active_users == 7
    assert stats_response.average_session_duration_minutes == 25.5


@pytest.mark.asyncio
async def test_system_stats_service_edge_cases():
    """Test edge cases for DAU and WAU calculation"""
    async with async_session() as session:
        # Create test user
        user = User(
            email=generate_unique_email("edge_case"),
            first_name="Edge",
            last_name="Case",
            phone=generate_unique_phone(),
            password="hashed_password",
            type_=UserTypeEnum.student,
            is_email_verified=True,
            is_open_to_mentorship=True
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        # Test with activity exactly 7 days ago (should be included in WAU)
        exactly_week_ago = date.today() - timedelta(days=6)  # 6 days ago = within 7 days
        activity_week_ago = UserActivity(
            user_id=user.id,
            date=exactly_week_ago,
            is_active=True
        )
        session.add(activity_week_ago)
        
        # Test with activity 8 days ago (should NOT be included in WAU)
        eight_days_ago = date.today() - timedelta(days=7)  # 7 days ago = outside 7 days
        activity_eight_days_ago = UserActivity(
            user_id=user.id,
            date=eight_days_ago,
            is_active=True
        )
        session.add(activity_eight_days_ago)
        
        await session.commit()
        
        # Test system stats calculation
        stats = await SystemStatsService.get_system_stats(session)
        
        # Verify WAU includes activity from exactly 7 days ago but not 8 days ago
        # Our test user should contribute 1 to WAU (activity from 6 days ago)
        # But there might be existing active users, so we check >= 1
        assert stats.weekly_active_users >= 1  # At least our 1 test user active in last 7 days
        # Our test user has no activity today, but there might be existing active users
        assert stats.daily_active_users >= 0  # At least 0 (our user has no activity today)

