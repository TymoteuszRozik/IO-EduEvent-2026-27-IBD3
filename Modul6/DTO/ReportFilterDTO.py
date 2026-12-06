from datetime import date
from pydantic import BaseModel


class ReportFilterDTO(BaseModel):
    date_from: date | None = None
    date_to: date | None = None
    category_id: int | None = None
    report_type: str = "summary"
