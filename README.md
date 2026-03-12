# Study & Mentoring Platform

A comprehensive platform for study and mentoring, built with FastAPI and AWS S3 integration for file storage.

## 🎯 Project Description

The platform provides a complete solution for:
- **Study**: Structured reading with bookmarks, notes, and translations
- **Mentoring**: Student-mentor relationship system with homework and questions
- **Communication**: Message exchange with file attachments
- **Content Management**: Administrative panel for user and content management

## 🏗️ Architecture

### Technology Stack
- **Backend**: FastAPI (Python 3.12)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Caching**: Redis
- **File Storage**: AWS S3 (with LocalStack for development)
- **Async Tasks**: Celery + Redis + RedBeat scheduler
- **Authentication**: JWT tokens + Google OAuth
- **Email**: AWS SES (with LocalStack for development)
- **Push Notifications**: Firebase (Android) + APNS (iOS)
- **Payments**: Stripe integration
- **Package Management**: Poetry
- **Containerization**: Docker + Docker Compose
- **Testing**: Pytest with async support
- **Monitoring**: Sentry integration

### Core Components
- **User Management**: Registration, authentication, user profiles, Google OAuth
- **Study**: Books, chapters, verses, bookmarks, translations, reading progress
- **Mentoring System**: Mentorship requests, student-mentor relationships
- **Homework System**: Homework assignments with files and statuses
- **Question System**: Verse-based questions with discussions
- **Messaging**: Message system with file attachments
- **Surveys**: Daily and weekly surveys for user engagement tracking
- **Statistics**: User activity, session stats, retention analytics
- **Push Notifications**: Firebase (Android) and APNS (iOS) support
- **Payments**: Stripe integration for subscription management
- **Admin Panel**: SQLAdmin for comprehensive data management

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Git
- Poetry (for local development)

### Installation and Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd code_sample
```

2. **Configure environment variables**
```bash
cp .env.server.template .env
# Edit the .env file with your settings
```

Fill out the .env file with appropriate values. Below is a list of environment variables used in this project, along with their descriptions and where to obtain their values:

#### Main Settings
- ```PROJECT_NAME```: The name of your project. Choose a descriptive name, e.g., StudyPlatform.
- ```ENVIRONMENT```: The environment the application is running in, such as local, development, staging, or production.
- ```DOMAIN```: The domain name of your application, e.g., localhost for local development.

#### PostgreSQL Settings
- ```POSTGRES_SERVER```: The server hostname or IP address where PostgreSQL is running, typically localhost for local development.
- ```POSTGRES_PORT```: The port on which PostgreSQL is listening. The default is 5432.
- ```POSTGRES_USER```: The PostgreSQL user with access to the database. Obtain this from your database setup.
- ```POSTGRES_PASSWORD```: The password for the PostgreSQL user. Set this securely in your environment.
- ```POSTGRES_DB```: The name of the PostgreSQL database. Create this in your database or obtain it from your DBA.

#### SMTP Settings (for Sending Emails)
- ```SMTP_HOST```: The SMTP server host for sending emails. For testing, you can use Mailtrap or AWS SES.
- ```SMTP_PORT```: The SMTP server port, typically 587 for TLS.
- ```SMTP_USER```: The SMTP server user credential. Obtain this from your SMTP provider.
- ```SMTP_PASSWORD```: The password for the SMTP user. Obtain this from your SMTP provider.
- ```EMAILS_FROM_EMAIL```: The email address from which emails will be sent, e.g., noreply@example.com.
- ```EMAILS_FROM_NAME```: The name that will appear in the "From" field of sent emails, e.g., StudyPlatform.

#### Superuser Settings
- ```FIRST_SUPERUSER```: The email address of the initial superuser. Use a valid email address for admin access, e.g., admin@example.com.
- ```FIRST_SUPERUSER_PASSWORD```: The password for the initial superuser. Set this securely.

#### AWS S3 Settings
- ```AWS_ACCESS_KEY_ID```: Your AWS access key ID for S3 access. Obtain this from your AWS IAM console.
- ```AWS_SECRET_ACCESS_KEY```: Your AWS secret access key for S3 access. Obtain this from your AWS IAM console.
- ```AWS_REGION```: The AWS region where your S3 bucket is located, e.g., us-east-1.
- ```S3_BUCKET_NAME```: The name of your S3 bucket for file storage.
- ```S3_ENDPOINT_URL```: The S3 endpoint URL. Use http://localhost:4566 for LocalStack development.

#### JWT Settings
- ```JWT_REFRESH_SECRET_KEY```: Secret key used for signing JWT refresh tokens. Generate a strong random string for this.
- ```JWT_SECRET_KEY```: Secret key used for signing JWT access tokens. Generate a strong random string for this.
- ```JWT_ALGORITHM```: The algorithm used for JWT encoding, typically HS256.
- ```JWT_EXP```: JWT expiration time in seconds, e.g., 3600 for 1 hour.
- ```JWT_REFRESH_EXP```: JWT refresh token expiration time in seconds, e.g., 86400 for 24 hours.

#### Redis Settings
- ```REDIS_HOST```: The Redis server hostname, typically localhost for local development.
- ```REDIS_PORT```: The Redis server port, typically 6379.
- ```REDIS_DB```: The Redis database number to use, typically 0.

#### Sentry Settings (if used)
- ```SENTRY_DSN```: The Data Source Name for Sentry to enable error logging and performance monitoring. Obtain this from your Sentry project settings.

#### Google OAuth Settings (if used)
- ```GOOGLE_CLIENT_ID```: The Client ID for Google OAuth. Obtain this from the Google Developer Console.
- ```GOOGLE_CLIENT_SECRET```: The Client Secret for Google OAuth. Obtain this from the Google Developer Console.
- ```GOOGLE_REDIRECT_URI```: The redirect URI for OAuth callbacks, e.g., http://localhost:8000/auth/google/callback.
- ```SECRET_KEY```: A secret key used for securing sessions. Generate a strong random string for this.

#### Firebase Settings (if used)
- ```FIREBASE_CREDENTIALS_PATH```: Path to your Firebase credentials JSON file. Obtain this from your Firebase Console.

#### APNS Settings (for Push Notifications on iOS, if used)
- ```APNS_KEY_PATH```: Path to your APNS key file (.p8). Obtain this from your Apple Developer account.
- ```APNS_BUNDLE_ID```: The bundle ID of your iOS application, e.g., com.example.myapp.
- ```USE_SANDBOX```: Set to true for the APNS sandbox environment or false for production.

#### Stripe Settings (if used)
- ```STRIPE_PRIVATE_KEY```: Your private API key for Stripe. Obtain this from your Stripe Dashboard.
- ```STRIPE_WEBHOOK_SECRET```: The webhook secret for Stripe to validate webhook events. Obtain this from your Stripe Dashboard.
- ```STRIPE_ACCOUNT_ID```: ID of stripe account, change stripe logic if needed.

#### Commission Settings (if used)
- ```VAT_PERCENT```: The VAT percentage used in your application, e.g., 20 for 20%.
- ```DEPOSIT_PERCENT```: The deposit percentage used in your application, e.g., 10 for 10%.

#### Session & Activity Settings
- ```SESSION_TIMEOUT_MINUTES```: Session timeout in minutes for inactive users (default: 60).
- ```BACKGROUND_TASK_CLEANUP_DAYS```: Days to keep background tasks before cleanup (default: 30).

#### Celery Settings
- ```CELERY_BROKER_URL```: Redis URL for Celery broker (default: redis://redis:6379/0).
- ```CELERY_RESULT_BACKEND```: Redis URL for Celery results (default: redis://redis:6379/1).
- ```REDBEAT_REDIS_URL```: Redis URL for RedBeat scheduler (default: redis://redis:6379/2).

#### OpenAI Settings (if used)
- ```OPENAI_API_KEY```: OpenAI API key for AI features.

#### Sentry Settings (if used)
- ```SENTRY_DSN```: Sentry DSN for error tracking and performance monitoring.

3. **Start the application**
```bash
# Start all services
docker-compose up -d --build

# Or only backend, celery and celery-beat (without restarting databases)
docker-compose up -d --build backend celery celery-beat
```

4. **Access services**
- **API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/api/docs
- **Admin Panel**: http://localhost:8000/admin

## 📚 Core Features

### 👥 User Management
- **User Types**: Admin, Mentor, User
- **Registration and authentication** with JWT tokens
- **User profiles** with mentoring settings
- **Mentorship request system**

### 📖 Study
- **Structured content**: Books → Chapters → Verses
- **Bookmarks** for saving important passages
- **Translations** with support for multiple versions
- **Search and navigation** through text

### 🎓 Mentoring System
- **Mentorship requests** with automatic matching
- **Student-mentor relationships** with active/inactive status
- **Homework assignments** with files and statuses
- **Verse-based questions** with discussions

### 💬 Communication
- **Message system** within questions and homework
- **File attachments** to messages and homework
- **Notifications** for new messages

### 📁 File Management
- **AWS S3 integration** for file storage
- **LocalStack** for local development
- **Support for various formats** (PDF, DOC, images, SVG)
- **Secure URLs** for file downloads

### 📊 Analytics & Surveys
- **User activity tracking** with daily activity records
- **Session statistics** and user engagement metrics
- **Retention analytics** for user behavior analysis
- **Daily surveys** for user feedback collection
- **Weekly surveys** for comprehensive user assessment
- **System statistics** for platform monitoring

## 🔧 Configuration

### Environment Variables

#### Basic Settings
```env
PROJECT_NAME=StudyPlatform
ENVIRONMENT=development
DOMAIN=localhost
```

#### Database
```env
POSTGRES_SERVER=postgres
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
POSTGRES_DB=study
```

#### AWS S3 (or LocalStack)
```env
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-bucket-name
S3_ENDPOINT_URL=http://localhost:4566  # For LocalStack
```

#### JWT Settings
```env
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256
JWT_EXP=3600
JWT_REFRESH_EXP=86400
```

#### Email (AWS SES)
```env
SMTP_HOST=email-smtp.us-east-1.amazonaws.com
SMTP_PORT=587
SMTP_USER=your-ses-user
SMTP_PASSWORD=your-ses-password
EMAILS_FROM_EMAIL=noreply@yourdomain.com
```

## 📁 Project Structure

```
bs.backend/
├── server/                    # Main application code
│   ├── admin/                # SQLAdmin panel
│   ├── apns_notification/    # iOS push notifications
│   ├── book/                 # Study module
│   │   ├── api/             # API endpoints
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   └── services/        # Business logic
│   ├── core/                # Core components
│   │   ├── aws/            # AWS integration
│   │   ├── celery/         # Background tasks
│   │   ├── postgres/       # Database settings
│   │   └── services/       # Core services
│   ├── firebase_notification/ # Android push notifications
│   ├── payment/             # Stripe payment integration
│   ├── user/               # User module with surveys and stats
│   └── alembic/            # Database migrations
├── tests/                   # Tests
│   ├── unit/               # Unit tests
│   ├── integration/        # Integration tests
│   └── conftest.py         # Test fixtures
├── docker/                 # Docker configuration
├── scripts/                # Utility scripts
├── pyproject.toml          # Poetry dependencies
└── Pipfile                 # Alternative pipenv dependencies
```

## 🧪 Testing

### Running Tests
```bash
# All tests
poetry run pytest

# Specific test
poetry run pytest tests/unit/test_user.py::test_user_registration

# With coverage
poetry run pytest --cov=server

# Integration tests
poetry run pytest tests/integration/

# Using Docker
docker-compose exec backend poetry run pytest
```

### Fixtures
- `generate_unique_email()` - generates unique emails for tests
- `generate_unique_phone()` - generates unique phone numbers
- Users with different roles (admin, mentor, student)

## 🔄 Database Migrations

### Creating Migration
```bash
# Using Makefile (recommended)
make migrations

# Or manually
docker-compose exec backend poetry run alembic revision --autogenerate -m "Description"
```

### Applying Migrations
```bash
# Using Makefile (recommended)
make migrate

# Or manually
docker-compose exec backend poetry run alembic upgrade head
```

### Migration Management
```bash
# View migration history
make alembic-history

# Downgrade one migration
make alembic-downgrade

# Merge migration heads
make alembic-merge-heads
```

## 🐳 Docker Commands

### Service Management
```bash
# Start all services
docker-compose up -d

# Start only backend, celery and celery-beat
docker-compose up -d backend celery celery-beat

# Stop all services
docker-compose down

# View logs
docker-compose logs -f backend
docker-compose logs -f celery
docker-compose logs -f celery-beat
```

### Container Operations
```bash
# Enter backend container
docker-compose exec backend bash

# Execute commands in container
docker-compose exec backend poetry run pytest
```

## 🛠️ Development Commands

### Using Makefile
```bash
# Install dependencies
make install

# Run code formatting
make black
make isort

# Run linting
make lint-flake8

# Run tests locally
make test-local

# Start service locally
make service

# Database operations
make migrate-local
make migrations-local
make alembic-downgrade-local
```

### Code Quality
```bash
# Format code with black
poetry run black ./server

# Sort imports with isort
poetry run isort ./server

# Run linting with flake8
poetry run flake8 ./server
```

## 📊 API Endpoints

> **📖 Complete API Documentation**: For comprehensive API documentation with detailed request/response examples, visit http://localhost:8000/api/docs when the application is running.

### Authentication
- `POST /api/v1/user/sign-up/` - User registration
- `POST /api/v1/user/login/` - User login
- `POST /api/v1/user/refresh/` - Token refresh
- `POST /api/v1/google/auth/` - Google OAuth authentication

### Users
- `GET /api/v1/user/profile/` - User profile
- `PATCH /api/v1/user/edit-account/` - Edit profile
- `DELETE /api/v1/user/delete-account/` - Delete account

### Mentoring
- `POST /api/v1/mentors/mentor-requests/` - Create mentorship request
- `GET /api/v1/mentors/student-mentors/my/` - My mentoring relationships
- `POST /api/v1/user/cancel-mentoring/` - Cancel mentoring

### Study
- `GET /api/v1/books/` - List books
- `GET /api/v1/books/{book_id}/chapters/` - Book chapters
- `GET /api/v1/chapters/{chapter_id}/verses/` - Chapter verses
- `GET /api/v1/reading-progress/` - Reading progress tracking
- `POST /api/v1/bookmarks/` - Create bookmarks

### Homework & Questions
- `GET /api/v1/homework/my/` - My homework assignments
- `POST /api/v1/homework/` - Create homework
- `PATCH /api/v1/homework/{id}/status` - Update status
- `GET /api/v1/questions/` - List questions
- `POST /api/v1/questions/` - Create question
- `GET /api/v1/questions/{id}/messages/` - Question messages

### Surveys & Analytics
- `GET /api/v1/daily-surveys/` - Daily surveys
- `POST /api/v1/daily-surveys/` - Submit daily survey
- `GET /api/v1/weekly-surveys/` - Weekly surveys
- `POST /api/v1/weekly-surveys/` - Submit weekly survey
- `GET /api/v1/user-activity/` - User activity tracking
- `GET /api/v1/system-stats/` - System statistics
- `GET /api/v1/retention-stats/` - User retention analytics

### Push Notifications
- `POST /api/v1/firebase/register/` - Register Firebase token
- `POST /api/v1/apns/register/` - Register APNS token
- `POST /api/v1/firebase/send/` - Send Firebase notification
- `POST /api/v1/apns/send/` - Send APNS notification

### Payments
- `POST /api/v1/payments/create-intent/` - Create payment intent
- `POST /api/v1/payments/webhook/` - Stripe webhook handler
- `GET /api/v1/payments/history/` - Payment history

## 🔒 Security

### Authentication
- JWT tokens with refresh mechanism
- Password hashing with Django PBKDF2
- Email and phone validation

### Authorization
- Role-based system (Admin, Mentor, User)
- Resource access control
- Protection against unauthorized access

### File Security
- MIME type validation
- File size restrictions
- Secure download URLs

## 🚀 Deployment

### Production
1. Configure AWS S3 bucket
2. Configure AWS SES for email
3. Update environment variables
4. Deploy with production configuration

### Monitoring
- Comprehensive logging
- Error tracking
- Performance metrics

## 📄 License

[Specify project license]

## 📞 Support

[Support contact information]
