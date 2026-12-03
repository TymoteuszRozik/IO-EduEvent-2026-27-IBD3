from typing import Protocol

from Modul6.DTO.ActivityDTO import ActivityDTO
from Modul6.DTO.EventSummaryDTO import EventSummaryDTO
from Modul6.DTO.ReportFilterDTO import ReportFilterDTO
from Modul6.DTO.UserSummaryDTO import UserSummaryDTO


class ExternalModulesPort(Protocol):

    def verify_token(self, token: str) -> UserSummaryDTO | None:
        ...

    def list_users(self) -> list[UserSummaryDTO]:
        ...

    def change_user_role(self, user_id: int, role_id: int) -> UserSummaryDTO | None:
        ...

    def list_events(self, filters: ReportFilterDTO) -> list[EventSummaryDTO]:
        ...

    def get_activity(self, filters: ReportFilterDTO) -> list[ActivityDTO]:
        ...

    def count_events_and_registrations(self, filters: ReportFilterDTO) -> dict:
        ...

    def get_attendance(self, filters: ReportFilterDTO) -> dict:
        ...
