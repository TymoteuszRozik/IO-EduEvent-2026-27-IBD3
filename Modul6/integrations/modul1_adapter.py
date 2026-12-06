from datetime import date
from sqlalchemy.orm import Session

from app.users.repository import UserRepository
from app.users.services import AuthService, UserService
from Modul6.DTO.ActivityDTO import ActivityDTO
from Modul6.DTO.EventSummaryDTO import EventSummaryDTO
from Modul6.DTO.ReportFilterDTO import ReportFilterDTO
from Modul6.DTO.UserSummaryDTO import UserSummaryDTO


class Modul1Adapter:

    def __init__(self, db: Session):
        self.db = db

    def verify_token(self, token: str) -> UserSummaryDTO | None:
        user = AuthService(self.db).verify_token(token)
        return UserSummaryDTO(id=user.id, email=user.email, role=user.role_name)

    def list_users(self) -> list[UserSummaryDTO]:
        users = UserRepository(self.db).list_all(limit=1000)
        return [
            UserSummaryDTO(id=u.id, email=u.email, role=u.role_name)
            for u in users
        ]

    def change_user_role(self, user_id: int, role_id: int) -> UserSummaryDTO | None:
        updated = UserService(self.db).assign_role(user_id=user_id, role_id=role_id)
        return UserSummaryDTO(id=updated.id, email=updated.email, role=updated.role_name)

    # tymczasowe dane z modulow 2, 3, 5
    def list_events(self, filters: ReportFilterDTO) -> list[EventSummaryDTO]:
        return [
            EventSummaryDTO(
                id=1,
                title="Konferencja AI w Edukacji",
                date=date(2026, 11, 20),
                category="Konferencja",
                organizer="anna.nowak@eduevent.pl",
                registrations=45,
            )
        ]

    def get_activity(self, filters: ReportFilterDTO) -> list[ActivityDTO]:
        return []

    def count_events_and_registrations(self, filters: ReportFilterDTO) -> dict:
        return {
            "total_events": 1,
            "total_registrations": 45,
            "total_cancellations": 5,
            "popular_categories": {"Konferencja": 45},
        }

    def get_attendance(self, filters: ReportFilterDTO) -> dict:
        return {
            "attendance_rate": 0.84,
            "organizer_activity": {"anna.nowak@eduevent.pl": 1},
        }