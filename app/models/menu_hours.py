from sqlalchemy import Column, Integer, Time, PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base

class MenuHours(Base):
    __tablename__ = "menu_hours"
    __table_args__ = (
        PrimaryKeyConstraint('store_id', 'day_of_week', 'start_time_local'),
    )

    store_id = Column(UUID(as_uuid=True), nullable=False)
    day_of_week = Column(Integer, nullable=False)
    start_time_local = Column(Time, nullable=False)
    end_time_local = Column(Time, nullable=False)
