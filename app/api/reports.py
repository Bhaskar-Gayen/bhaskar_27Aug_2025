from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.core.database import get_db
from app.models.report import Report, ReportStatus
from app.schemas.report import ReportTriggerResponse, ReportStatusResponse
from app.tasks.report_tasks import generate_report_task
import uuid
import pandas as pd
import logging

from app.services.csv_service import read_csv_content

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/trigger_report", response_model=ReportTriggerResponse)
async def trigger_report(db: AsyncSession = Depends(get_db)):
    try:
        report_id = str(uuid.uuid4())

        new_report = Report(
            report_id=report_id,
            status=ReportStatus.PENDING,
            created_at=datetime.now()
        )
        db.add(new_report)
        await db.commit()  
        await db.refresh(new_report)  

        generate_report_task.delay(report_id)

        logger.info(f"Report {report_id} triggered successfully")
        return ReportTriggerResponse(report_id=report_id)

    except Exception as e:
        logger.error(f"Error triggering report: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to trigger report generation")


@router.get("/get_report/{report_id}")
async def get_report(report_id: str, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(Report).where(Report.report_id == report_id))
        report = result.scalar_one_or_none()

        if not report:
            raise HTTPException(status_code=404, detail="Report not found")

        if report.status in [ReportStatus.PENDING, ReportStatus.RUNNING]:
            return ReportStatusResponse(status="Running")

        if report.status == ReportStatus.COMPLETE:
            csv_content = read_csv_content(report.file_path)
            return ReportStatusResponse(status="Complete", data=csv_content or [])

        return ReportStatusResponse(
            status="Failed",
            error=report.error_message or "Report generation failed"
        )   

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting report {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve report")


@router.get("/get_report_csv/{report_id}")
async def get_report_csv(report_id: str, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(Report).where(Report.report_id == report_id))
        report = result.scalar_one_or_none()
        print("report:", report.file_path)

        if not report:
            raise HTTPException(status_code=404, detail="Report not found")

        if report.status != ReportStatus.COMPLETE:
            raise HTTPException(status_code=400, detail=f"Report is {report.status.value}")

        df = pd.read_csv(report.file_path)
        csv_content = df.to_csv(index=False)
        if not csv_content:
            raise HTTPException(status_code=404, detail="Report file not found")

        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=report_{report_id}.csv"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading report {report_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to download report")
