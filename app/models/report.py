
from sqlalchemy import Column, String, DateTime, Text, Enum
from app.core.database import Base
from sqlalchemy.dialects.postgresql import UUID
import uuid
import enum

class ReportStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"

class Report(Base):
    __tablename__ = "reports"
    
    report_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(Enum(ReportStatus), default=ReportStatus.PENDING)
    created_at = Column(DateTime)
    completed_at = Column(DateTime, nullable=True)
    file_path = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)