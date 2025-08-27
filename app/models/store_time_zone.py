from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid


class StoreTimezone(Base):
    __tablename__ = "store_timezone"

    store_id = Column(UUID(as_uuid=True),primary_key=True, nullable=False)
    timezone_str = Column(String(50), nullable=False)
