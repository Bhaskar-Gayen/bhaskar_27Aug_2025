from celery import Task
from app.core.celery_app import celery_app
from app.utils.csv_generator import CSVGenerator
from app.services.report_service import StoreReportService
from app.models.report import Report, ReportStatus
from app.core.database import AsyncSessionLocal
from datetime import datetime
import logging
from sqlalchemy import select
import asyncio

logger = logging.getLogger(__name__)

class CallbackTask(Task):
    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"Task {task_id} succeeded")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"Task {task_id} failed: {exc}")

@celery_app.task(bind=True, base=CallbackTask, max_retries=3)
def generate_report_task(self, report_id: str):
    logger.info(f"Celery task started for report_id={report_id}")
    return asyncio.run(_generate_report(report_id))

async def _generate_report(report_id: str):
    async with AsyncSessionLocal() as db:
        try:
            logger.info(f"Fetching report {report_id} from database")
            result = await db.execute(select(Report).where(Report.report_id == report_id))
            report = result.scalars().first()

            if not report:
                logger.error(f"Report {report_id} not found")
                raise ValueError(f"Report {report_id} not found")

            report.status = ReportStatus.RUNNING
            await db.commit()
            logger.info(f"Report {report_id} status set to RUNNING")

            service = StoreReportService(db_session_factory=AsyncSessionLocal, max_workers=10)
            logger.info("Generating report data")
            report_data = await service.generate_report()
            logger.info(f"Report data generated for {len(report_data)} stores")

            file_path = f"reports/{report_id}.csv"
            csv_generator = CSVGenerator()
            csv_generator.validate_report_data(report_data)
            logger.info("CSV data validated")
            csv_generator.generate_csv_with_summary(report_data, file_path)
            logger.info(f"CSV file generated at {file_path}")

            report.status = ReportStatus.COMPLETE
            report.file_path = file_path
            report.completed_at = datetime.now()
            await db.commit()
            logger.info(f"Report {report_id} marked as COMPLETE")

            return {"report_id": report_id, "file_path": file_path}

        except Exception as exc:
            await db.rollback()
            logger.error(f"Error generating report {report_id}: {exc}")
            raise exc
