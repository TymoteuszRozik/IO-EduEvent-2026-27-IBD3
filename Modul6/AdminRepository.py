from sqlalchemy.orm import Session

from Modul6.DTO.ActivityDTO import ActivityDTO
from Modul6.DTO.EventSummaryDTO import EventSummaryDTO
from Modul6.DTO.ReportFilterDTO import ReportFilterDTO
from Modul6.DTO.UserSummaryDTO import UserSummaryDTO
from Modul6.integrations.ports import ExternalModulesPort
from Modul6.models import Category


class AdminRepository:
    def __init__(
        self,
        db_session: Session,
        external_modules: ExternalModulesPort,
    ):
        self.db_session = db_session
        self.external = external_modules

    def get_all_categories(self, only_active: bool = False) -> list[Category]:
        query = self.db_session.query(Category)
        if only_active:
            query = query.filter(Category.is_active.is_(True))
        return query.order_by(Category.id).all()

    def get_category(self, category_id: int) -> Category | None:
        return (
            self.db_session.query(Category)
            .filter(Category.id == category_id)
            .first()
        )

    def exists_category_by_name(
        self, name: str, exclude_id: int | None = None
    ) -> bool:
        query = self.db_session.query(Category.id).filter(Category.name == name)
        if exclude_id is not None:
            query = query.filter(Category.id != exclude_id)
        return query.first() is not None

    def save_category(self, category: Category) -> Category:
        self.db_session.add(category)
        self.db_session.commit()
        self.db_session.refresh(category)
        return category

    def list_users(self) -> list[UserSummaryDTO]:
        return self.external.list_users()

    def change_user_role(self, user_id: int, role_id: int) -> UserSummaryDTO | None:
        return self.external.change_user_role(user_id, role_id)

    def list_events(self, filters: ReportFilterDTO) -> list[EventSummaryDTO]:
        return self.external.list_events(filters)

    def get_activity(self, filters: ReportFilterDTO) -> list[ActivityDTO]:
        return self.external.get_activity(filters)

    def count_events_and_registrations(self, filters: ReportFilterDTO) -> dict:
        return self.external.count_events_and_registrations(filters)

    def get_attendance(self, filters: ReportFilterDTO) -> dict:
        return self.external.get_attendance(filters)
