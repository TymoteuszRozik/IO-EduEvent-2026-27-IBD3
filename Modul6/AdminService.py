import csv
import io

from Modul6.AdminRepository import AdminRepository
from Modul6.DTO.ActivityDTO import ActivityDTO
from Modul6.DTO.EventSummaryDTO import EventSummaryDTO
from Modul6.DTO.ReportFilterDTO import ReportFilterDTO
from Modul6.DTO.ReportFormat import ReportFormat
from Modul6.DTO.ReportSummaryDTO import ReportSummaryDTO
from Modul6.DTO.UserSummaryDTO import UserSummaryDTO
from Modul6.exceptions import ConflictError, NotFoundError, ValidationError
from Modul6.models import Category


class AdminService:
    def __init__(self, repository: AdminRepository):
        self.repository = repository

    def list_categories(self, only_active: bool = False) -> list[Category]:
        return self.repository.get_all_categories(only_active=only_active)

    def create_category(self, name: str, description: str) -> Category:
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Nazwa kategorii nie może być pusta")
        if self.repository.exists_category_by_name(clean_name):
            raise ConflictError("Kategoria już istnieje")
        category = Category(
            name=clean_name, description=description.strip(), is_active=True
        )
        return self.repository.save_category(category)

    def update_category(
        self, category_id: int, name: str, description: str, is_active: bool
    ) -> Category:
        category = self.repository.get_category(category_id)
        if category is None:
            raise NotFoundError(f"Kategoria o id={category_id} nie istnieje")

        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Nazwa kategorii nie może być pusta")
        if self.repository.exists_category_by_name(clean_name, exclude_id=category_id):
            raise ConflictError("Kategoria o tej nazwie już istnieje")

        category.name = clean_name
        category.description = description.strip()
        category.is_active = is_active
        return self.repository.save_category(category)

    def deactivate_category(self, category_id: int) -> Category:
        category = self.repository.get_category(category_id)
        if category is None:
            raise NotFoundError(f"Kategoria o id={category_id} nie istnieje")
        category.is_active = False
        return self.repository.save_category(category)

    def list_users(self) -> list[UserSummaryDTO]:
        return self.repository.list_users()

    def change_user_role(
        self, user_id: int, role_id: int, current_admin_id: int | None = None
    ) -> UserSummaryDTO:
        if current_admin_id is not None and user_id == current_admin_id:
            raise ValidationError("Nie można zmienić własnej roli")
        try:
            updated = self.repository.change_user_role(user_id=user_id, role_id=role_id)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if updated is None:
            raise NotFoundError(f"Użytkownik o id={user_id} nie istnieje")
        return updated

    def validate_date_range(self, filters: ReportFilterDTO) -> bool:
        if filters.date_from and filters.date_to and filters.date_from > filters.date_to:
            raise ValidationError("Niepoprawny zakres dat")
        return True

    def list_events(self, filters: ReportFilterDTO) -> list[EventSummaryDTO]:
        self.validate_date_range(filters)
        return self.repository.list_events(filters)

    def get_activity(self, filters: ReportFilterDTO) -> list[ActivityDTO]:
        self.validate_date_range(filters)
        return self.repository.get_activity(filters)

    def build_report(self, filters: ReportFilterDTO) -> ReportSummaryDTO:
        self.validate_date_range(filters)
        stats = self.repository.count_events_and_registrations(filters)
        attendance = self.repository.get_attendance(filters)
        return ReportSummaryDTO(
            total_events=stats["total_events"],
            total_registrations=stats["total_registrations"],
            total_cancellations=stats["total_cancellations"],
            attendance_rate=attendance["attendance_rate"],
            popular_categories=stats["popular_categories"],
            organizer_activity=attendance["organizer_activity"],
        )

    def export_report(
        self, filters: ReportFilterDTO, format: ReportFormat = ReportFormat.CSV
    ) -> bytes:
        if format != ReportFormat.CSV:
            raise ValidationError(f"Nieobsługiwany format raportu: {format}")

        report = self.build_report(filters)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "total_events",
            "total_registrations",
            "total_cancellations",
            "attendance_rate",
            "popular_categories",
            "organizer_activity",
        ])
        writer.writerow([
            report.total_events,
            report.total_registrations,
            report.total_cancellations,
            report.attendance_rate,
            report.popular_categories,
            report.organizer_activity,
        ])
        return output.getvalue().encode("utf-8")
