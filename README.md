# Report Generation API

A FastAPI-based asynchronous report generation system using Celery, Redis, and PostgreSQL.

## Project Structure

```
report-generation-api/
├── app/
│   ├── api/           # API endpoints and dependencies
│   ├── core/          # Core configurations (database, celery)
│   ├── models/        # SQLAlchemy database models
│   ├── schemas/       # Pydantic schemas for validation
│   ├── services/      # Business logic layer
│   ├── tasks/         # Celery background tasks
│   └── utils/         # Utility functions
├── alembic/           # Database migrations
├── tests/             # Test files
├── requirements.txt   # Python dependencies
├── .env              # Environment variables
├── docker-compose.yml # Docker services configuration
└── README.md         # Project documentation
```

## Setup Instructions

1. Create virtual environment
2. Install dependencies: `pip install -r requirements.txt`
3. Set up environment variables in `.env`
4. Run database migrations: `alembic upgrade head`
5. Start services: `docker-compose up`

## API Endpoints

- `POST /trigger_report` - Trigger report generation
- `GET /get_report/{report_id}` - Get report status or download
