from dotenv import load_dotenv
# Load .test_env before anything else
load_dotenv(".env.test", override=True)

import logging
import os
import subprocess
import asyncio
import psycopg2
import pytest
import pytest_asyncio
import jwt
import random
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI
from httpx import AsyncClient
from passlib.hash import django_pbkdf2_sha256 as handler
from typing import AsyncGenerator
from sqlalchemy import select
from server.book.models.book import Language
from server.user.services.user_service import UserService
from server.user.schemas.user_schema import UserRegistrationSchema, UserLoginSchema
from server.core.postgres.setup_db import async_session
from server.user.services.jwt_auth_service import SettingsJWT
from server.user.enums.user_enums import UserTypeEnum
from unittest.mock import patch

# Patch Celery email task globally for all imports
patcher = patch("server.core.celery.tasks.send_email_task.delay", lambda *a, **k: None)
patcher.start()

# Patch S3 operations globally for all imports to avoid timeouts
s3_patcher = patch("server.core.aws.s3.book_cover_manager.BookCoverManager.upload_book_cover", return_value=("test/key/cover.jpg", "cover.jpg", 1024))
s3_patcher.start()

s3_patcher2 = patch("server.core.aws.s3.book_cover_manager.BookCoverManager.get_cover_url", return_value="https://test-bucket.s3.amazonaws.com/test/key/cover.jpg")
s3_patcher2.start()

s3_patcher3 = patch("server.core.aws.s3.book_cover_manager.BookCoverManager.delete_book_cover", return_value=True)
s3_patcher3.start()

s3_patcher4 = patch("server.core.aws.s3.homework_file_manager.HomeworkFileManager.upload_homework_file", return_value=("test/key/file.txt", "file.txt", 1024))
s3_patcher4.start()

s3_patcher5 = patch("server.core.aws.s3.homework_file_manager.HomeworkFileManager.get_file_url", return_value="https://test-bucket.s3.amazonaws.com/test/key/file.txt")
s3_patcher5.start()

s3_patcher6 = patch("server.core.aws.s3.homework_file_manager.HomeworkFileManager.delete_homework_file", return_value=True)
s3_patcher6.start()

# Patch bucket existence checks to avoid timeouts
s3_patcher7 = patch("server.core.aws.s3.book_cover_manager.BookCoverManager.ensure_bucket_exists", return_value=True)
s3_patcher7.start()

s3_patcher8 = patch("server.core.aws.s3.homework_file_manager.HomeworkFileManager.ensure_bucket_exists", return_value=True)
s3_patcher8.start()

# Patch message file S3 operations
s3_patcher_message1 = patch("server.core.aws.s3.message_file_manager.MessageFileManager.upload_message_file", return_value=("test/key/file.txt", "file.txt", 1024))
s3_patcher_message1.start()

s3_patcher_message2 = patch("server.core.aws.s3.message_file_manager.MessageFileManager.get_file_url", return_value="https://test-bucket.s3.amazonaws.com/test/key/file.txt")
s3_patcher_message2.start()

s3_patcher_message3 = patch("server.core.aws.s3.message_file_manager.MessageFileManager.delete_message_file", return_value=True)
s3_patcher_message3.start()

s3_patcher_message4 = patch("server.core.aws.s3.message_file_manager.MessageFileManager.ensure_bucket_exists", return_value=True)
s3_patcher_message4.start()

# Patch AWS client creation to avoid any real AWS connections
aws_patcher = patch("server.core.aws.aws_manager.AWSManager._get_client")
aws_patcher.start()

aws_patcher2 = patch("server.core.aws.aws_manager.AWSManager._get_resource")
aws_patcher2.start()


# Utility functions for test helpers
def generate_unique_phone():
    """Generate unique phone number for tests"""
    random_part = random.randint(10000000, 99999999)  # Add random 8-digit number
    return f"+123{random_part}"


def generate_unique_email(prefix="test"):
    """Generate unique email for tests"""
    random_part = random.randint(100000, 999999)  # Add random 6-digit number
    return f"{prefix}{random_part}@example.com"


def create_jwt_token(user_id: int, email: str, user_type: str, secret_key: str, algorithm: str = "HS256"):
    """Create JWT token for testing"""
    from datetime import datetime, timedelta, timezone
    import jwt
    
    payload = {
        "user_id": user_id,
        "email": email,
        "type": user_type,
        "exp": datetime.now(timezone.utc) + timedelta(hours=24)
    }
    return jwt.encode(payload, secret_key, algorithm=algorithm)


async def create_test_user(session, email: str, phone: str, user_type, first_name="Test", last_name="User"):
    """Create a test user in database"""
    from server.user.models.user import User
    from passlib.hash import django_pbkdf2_sha256 as handler
    
    user = User(
        email=email,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        password=handler.hash("TestPassword123!"),
        type_=user_type,
        active=True,
        is_email_verified=True
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def create_test_user_with_token(session, email: str, phone: str, user_type, first_name="Test", last_name="User"):
    """Create a test user and return user object with JWT token"""
    from server.user.services.jwt_auth_service import SettingsJWT
    
    user = await create_test_user(session, email, phone, user_type, first_name, last_name)
    jwt_settings = SettingsJWT()
    token = create_jwt_token(user.id, user.email, user.type_.value, jwt_settings.JWT_SECRET_KEY, jwt_settings.JWT_ALGORITHM)
    return user, token


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture()
async def async_api_client(apply_migrations, app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    from httpx import ASGITransport
    print("USING ASGITransport")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac



@pytest.fixture(autouse=True)
def patch_env_file(apply_migrations, monkeypatch):
    # Patch env_file for all CustomBaseSettings descendants
    from server.config import CustomBaseSettings
    CustomBaseSettings.model_config["env_file"] = ".env.test"


@pytest.fixture(scope="session", autouse=True)
def apply_migrations():
    drop_all_tables()
    alembic_ini_path = os.path.abspath("server/alembic.ini")
    print(alembic_ini_path)
    print("POSTGRES_SERVER:", os.environ.get("POSTGRES_SERVER"))
    try:
        result = subprocess.run(
            ["alembic", "-c", "server/alembic.ini", "upgrade", "head"],
            capture_output=True,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        raise
    print(result.stdout)
    print(result.stderr)
    yield

    # Drop all tables after tests
    drop_all_tables()


def drop_all_tables():
    dbname = os.environ["POSTGRES_DB"]
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    host = os.environ.get("POSTGRES_SERVER", "localhost")
    port = os.environ.get("POSTGRES_PORT", 5432)

    conn = psycopg2.connect(
        dbname=dbname, user=user, password=password, host=host, port=port
    )
    conn.autocommit = True
    cur = conn.cursor()
    # Drop all tables
    cur.execute("""
        DO $$
        DECLARE
            r RECORD;
        BEGIN
            FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = current_schema()) LOOP
                EXECUTE 'DROP TABLE IF EXISTS ' || quote_ident(r.tablename) || ' CASCADE';
            END LOOP;
        END $$;
    """)
    # Drop all enums
    cur.execute("""
        DO $$
        DECLARE
            r RECORD;
        BEGIN
            FOR r IN (
                SELECT t.typname FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = current_schema())
                GROUP BY t.typname
            ) LOOP
                EXECUTE 'DROP TYPE IF EXISTS ' || quote_ident(r.typname) || ' CASCADE';
            END LOOP;
        END $$;
    """)
    cur.close()
    conn.close()


@pytest.fixture(autouse=True)
def ensure_migrations(apply_migrations):
    pass


@pytest.fixture(scope="session")
def app(apply_migrations):
    from server.main import app as fastapi_app
    return fastapi_app


@pytest_asyncio.fixture(autouse=True)
async def create_base_user(monkeypatch):
    """Create a base user before each test and return sing_up result."""
    async with async_session() as session:
        email = generate_unique_email("baseuser")
        password = "BaseUser123!"
        login_data = UserLoginSchema(email=email, password=password)
        try:
            result = await UserService().user_login(login_data.email, login_data.password, session)
        except:
            result = None

        if not result:
            user_data = UserRegistrationSchema(
                email=email,
                first_name="Base",
                last_name="User",
                phone=generate_unique_phone(),
                password=password,
                confirm_password=password
            )
            try:
                result = await UserService().sing_up(user_data, session)
            except Exception:
                raise

        return result

@pytest_asyncio.fixture()
async def base_user_token(create_base_user):
    """Access token for base user."""
    return create_base_user["access_token"]



@pytest_asyncio.fixture()
async def base_language():
    """Create a base language and return its id."""
    async with async_session() as session:
        code = "en"
        name = "English"
        result = await session.execute(select(Language).where(Language.code == code))
        language = result.scalars().first()
        if not language:
            language = Language(code=code, name=name)
            session.add(language)
            await session.commit()
            await session.refresh(language)

        return language.id

@pytest_asyncio.fixture()
async def admin_token():
    """Create an admin user and return access token."""
    from server.user.models.user import User

    async with async_session() as session:
        # Check if admin user already exists
        email = generate_unique_email("admin")
        result = await session.execute(select(User).where(User.email == email))
        admin_user = result.scalars().first()
        
        if not admin_user:
            # Create admin user
            admin_user = User(
                email=email,
                first_name="Admin",
                last_name="User",
                phone=generate_unique_phone(),
                password=handler.hash("AdminPassword123!"),
                type_=UserTypeEnum.admin,
                active=True,
                is_email_verified=True
            )
            session.add(admin_user)
            await session.commit()
            await session.refresh(admin_user)
        
        # Generate JWT token
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": admin_user.id,
            "email": admin_user.email,
            "type": admin_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        
        token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
        return token


@pytest_asyncio.fixture()
async def student_with_mentor():
    """Create a student user with a mentor and return access token."""
    from server.user.models.user import User

    async with async_session() as session:
        # Create mentor first
        mentor_email = generate_unique_email("mentor")
        result = await session.execute(select(User).where(User.email == mentor_email))
        mentor = result.scalars().first()
        
        if not mentor:
            mentor = User(
                email=mentor_email,
                first_name="Mentor",
                last_name="User",
                phone=generate_unique_phone(),
                password=handler.hash("MentorPassword123!"),
                type_=UserTypeEnum.user,
                active=True,
                is_email_verified=True
            )
            session.add(mentor)
            await session.commit()
            await session.refresh(mentor)
        
        # Create student with mentor
        student_email = generate_unique_email("student")
        result = await session.execute(select(User).where(User.email == student_email))
        student = result.scalars().first()
        
        if not student:
            student = User(
                email=student_email,
                first_name="Student",
                last_name="User",
                phone=generate_unique_phone(),
                password=handler.hash("StudentPassword123!"),
                type_=UserTypeEnum.user,
                active=True,
                is_email_verified=True
            )
            session.add(student)
            await session.commit()
            await session.refresh(student)
            
            # Create StudentMentor relationship
            from server.user.models.user import StudentMentor
            relationship = StudentMentor(
                student_id=student.id,
                mentor_id=mentor.id,
                is_active=True
            )
            session.add(relationship)
            await session.commit()
        
        # Generate JWT token for student
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": student.id,
            "email": student.email,
            "type": student.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        
        token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
        return token


@pytest_asyncio.fixture()
async def student_without_mentor():
    """Create a student user without a mentor and return access token."""
    from server.user.models.user import User

    async with async_session() as session:
        # Create student without mentor
        student_email = generate_unique_email("student_no_mentor")
        result = await session.execute(select(User).where(User.email == student_email))
        student = result.scalars().first()
        
        if not student:
            student = User(
                email=student_email,
                first_name="Student",
                last_name="NoMentor",
                phone=generate_unique_phone(),
                password=handler.hash("StudentPassword123!"),
                type_=UserTypeEnum.user,
                active=True,
                is_email_verified=True
            )
            session.add(student)
            await session.commit()
            await session.refresh(student)
        else:
            # Ensure user type is always 'user' for these tests
            student.type_ = UserTypeEnum.user
            await session.commit()
            await session.refresh(student)
        
        # Generate JWT token for student
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": student.id,
            "email": student.email,
            "type": student.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        
        token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
        return token


@pytest_asyncio.fixture()
async def mentor_token():
    """Create a mentor user and return access token."""
    from server.user.models.user import User

    async with async_session() as session:
        # Check if mentor user already exists
        email = generate_unique_email("mentor_token")
        result = await session.execute(select(User).where(User.email == email))
        mentor_user = result.scalars().first()
        
        if not mentor_user:
            # Create mentor user
            mentor_user = User(
                email=email,
                first_name="Mentor",
                last_name="User",
                phone=generate_unique_phone(),
                password=handler.hash("MentorPassword123!"),
                type_=UserTypeEnum.mentor,
                active=True,
                is_email_verified=True,
                is_open_to_mentorship=True
            )
            session.add(mentor_user)
            await session.commit()
            await session.refresh(mentor_user)
        
        # Generate JWT token
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": mentor_user.id,
            "email": mentor_user.email,
            "type": mentor_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        
        token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
        return token


@pytest_asyncio.fixture()
async def another_user_token():
    """Create another user and return access token."""
    from server.user.models.user import User

    async with async_session() as session:
        # Check if another user already exists
        email = generate_unique_email("another_user")
        result = await session.execute(select(User).where(User.email == email))
        another_user = result.scalars().first()
        
        if not another_user:
            # Create another user
            another_user = User(
                email=email,
                first_name="Another",
                last_name="User",
                phone=generate_unique_phone(),
                password=handler.hash("AnotherPassword123!"),
                type_=UserTypeEnum.user,
                active=True,
                is_email_verified=True
            )
            session.add(another_user)
            await session.commit()
            await session.refresh(another_user)
        
        # Generate JWT token
        jwt_settings = SettingsJWT()
        payload = {
            "user_id": another_user.id,
            "email": another_user.email,
            "type": another_user.type_.value,
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        
        token = jwt.encode(payload, jwt_settings.JWT_SECRET_KEY, algorithm=jwt_settings.JWT_ALGORITHM)
        return token


@pytest_asyncio.fixture()
async def test_users_with_mentorship():
    """Create test users with different mentorship status."""
    from server.user.models.user import User

    async with async_session() as session:
        # Create users with different mentorship status
        users_data = [
            {
                "email": "open1@example.com",
                "first_name": "Open1",
                "last_name": "User",
                "phone": generate_unique_phone(),
                "type_": UserTypeEnum.user,
                "is_open_to_mentorship": True
            },
            {
                "email": "open2@example.com",
                "first_name": "Open2",
                "last_name": "User",
                "phone": generate_unique_phone(),
                "type_": UserTypeEnum.user,
                "is_open_to_mentorship": True
            },
            {
                "email": "closed@example.com",
                "first_name": "Closed",
                "last_name": "User",
                "phone": generate_unique_phone(),
                "type_": UserTypeEnum.user,
                "is_open_to_mentorship": False
            }
        ]
        
        created_users = []
        for user_data in users_data:
            # Check if user already exists
            result = await session.execute(select(User).where(User.email == user_data["email"]))
            user = result.scalars().first()
            
            if not user:
                user = User(
                    email=user_data["email"],
                    first_name=user_data["first_name"],
                    last_name=user_data["last_name"],
                    phone=user_data["phone"],
                    password=handler.hash("TestPassword123!"),
                    type_=user_data["type_"],
                    active=True,
                    is_email_verified=True,
                    is_open_to_mentorship=user_data["is_open_to_mentorship"]
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)
            
            created_users.append(user)
        
        return created_users


@pytest_asyncio.fixture()
async def test_books(admin_token, base_language, async_api_client):
    """Create test books for testing"""
    
    # Create translation
    translation_response = await async_api_client.post(
        "/api/v1/translations/",
        json={
            "name": "Test Translation",
            "code": "test",
            "language_id": base_language
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    translation_id = translation_response.json()['id']
    
    # Create test books
    books_data = [
        {"name": "Genesis", "code": "gen", "translation_id": translation_id, "order": 3},
        {"name": "Exodus", "code": "exo", "translation_id": translation_id, "order": 1},
        {"name": "Leviticus", "code": "lev", "translation_id": translation_id, "order": 2}
    ]
    
    books = []
    for book_data in books_data:
        response = await async_api_client.post(
            "/api/v1/books/",
            json=book_data,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        books.append(response.json())
    
    return books


@pytest_asyncio.fixture()
async def test_student_user():
    """Create a test student user with token"""
    
    async with async_session() as session:
        email = generate_unique_email("student")
        phone = generate_unique_phone()
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.user, "Test", "Student"
        )
        return {"user": user, "token": token, "headers": {"Authorization": f"Bearer {token}"}}


@pytest_asyncio.fixture()
async def test_mentor_user():
    """Create a test mentor user with token"""
    
    async with async_session() as session:
        email = generate_unique_email("mentor")
        phone = generate_unique_phone()
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.mentor, "Test", "Mentor"
        )
        return {"user": user, "token": token, "headers": {"Authorization": f"Bearer {token}"}}


@pytest_asyncio.fixture()
async def test_admin_user():
    """Create a test admin user with token"""
    
    async with async_session() as session:
        email = generate_unique_email("admin")
        phone = generate_unique_phone()
        user, token = await create_test_user_with_token(
            session, email, phone, UserTypeEnum.admin, "Test", "Admin"
        )
        return {"user": user, "token": token, "headers": {"Authorization": f"Bearer {token}"}}


@pytest_asyncio.fixture()
async def test_user_pair():
    """Create a pair of test users (student and mentor) with tokens"""
    
    async with async_session() as session:
        # Create student
        student_email = generate_unique_email("student")
        student_phone = generate_unique_phone()
        student, student_token = await create_test_user_with_token(
            session, student_email, student_phone, UserTypeEnum.user, "Test", "Student"
        )
        
        # Create mentor
        mentor_email = generate_unique_email("mentor")
        mentor_phone = generate_unique_phone()
        mentor, mentor_token = await create_test_user_with_token(
            session, mentor_email, mentor_phone, UserTypeEnum.mentor, "Test", "Mentor"
        )
        
        return {
            "student": {"user": student, "token": student_token, "headers": {"Authorization": f"Bearer {student_token}"}},
            "mentor": {"user": mentor, "token": mentor_token, "headers": {"Authorization": f"Bearer {mentor_token}"}}
        }
