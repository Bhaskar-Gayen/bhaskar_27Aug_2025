from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

class ReportTriggerResponse(BaseModel):
    report_id: str

class ReportStatusResponse(BaseModel):
    status: str
    data: Optional[List[Dict]] = None
    error: Optional[str] = None
    
class ReportInfo(BaseModel):
    report_id: str
    status: str
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True

