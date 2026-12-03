from pydantic import BaseModel

class ReportSummaryDTO(BaseModel):
    total_events: int
    total_registrations: int
    total_cancellations: int
    attendance_rate : float
    popular_categories : dict
    organizer_activity : dict