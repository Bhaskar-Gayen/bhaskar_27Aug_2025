from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import reports
from app.core.database import engine, Base
from app.core.database import redis_client
from app.config import settings
import logging
from contextlib import asynccontextmanager
from app.models import *

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.info("Application starting up...")

    try: 
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all, checkfirst=True)
        logging.info("Database tables created successfully.")

        await redis_client.ping()
        logging.info("Redis connection successful.")
    except Exception as e:
        logging.error(f"Error during startup: {str(e)}")
        raise RuntimeError("Startup failed") from e   
    yield  
    logging.info("Application shutting down...")
    await engine.dispose()
    await redis_client.close()

app = FastAPI(
    title=settings.app_name,
    description="Asynchronous Report Generation API using Celery and Redis",
    version=settings.app_version,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    reports.router,
    prefix="/api",
    tags=["reports"]
)

@app.get("/")
async def root():
    return {
        "message": settings.app_name,
        "endpoints": {
            "trigger_report": "/api/trigger_report",
            "get_report": "/api/get_report/{report_id}",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    return {"status": settings.app_name,
            "version": settings.app_version,
            "dbconnection": "success",
            "redisconnection": "success",
            "docs": "/docs"}