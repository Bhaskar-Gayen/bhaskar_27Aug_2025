from celery.worker.control import active
from sqlalchemy import Column, TIMESTAMP, PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Enum
import enum
import uuid

from app.core.database import Base



class StoreStatusEnum(str, enum.Enum):
    active = "active"
    inactive = "inactive"

class StoreStatus(Base):
    __tablename__ = "store_status"
    __table_args__ = (
        PrimaryKeyConstraint('store_id', 'status', 'timestamp_utc'),
    )

    store_id = Column(UUID(as_uuid=True))
    status = Column(Enum(StoreStatusEnum, native_enum=True), nullable=False)
    timestamp_utc = Column(TIMESTAMP, nullable=False)
