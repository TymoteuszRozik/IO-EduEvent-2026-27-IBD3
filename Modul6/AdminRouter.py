from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response, status

from Modul6.AdminService import AdminService
from Modul6.DTO.ActivityDTO import ActivityDTO
from Modul6.DTO.CategoryDTO import (
    CategoryCreateDTO,
    CategoryResponseDTO,
    CategoryUpdateDTO,
)
from Modul6.DTO.EventSummaryDTO import EventSummaryDTO
from Modul6.DTO.ReportFilterDTO import ReportFilterDTO
from Modul6.DTO.ReportFormat import ReportFormat
from Modul6.DTO.ReportSummaryDTO import ReportSummaryDTO
from Modul6.DTO.UserSummaryDTO import UserRoleUpdateDTO, UserSummaryDTO
from Modul6.exceptions import ConflictError, NotFoundError, ValidationError


def get_report_filters(
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: int | None = None,
    report_type: str = "summary",
) -> ReportFilterDTO:
    return ReportFilterDTO(
        date_from=date_from,
        date_to=date_to,
        category_id=category_id,
        report_type=report_type,
    )


class AdminRouter:
    def __init__(self, service: AdminService, require_admin=None):
        self.service = service
        self.require_admin = require_admin
        self.router = APIRouter(prefix="/admin", tags=["Admin"])
        self._register_routes()

    def _register_routes(self):
        deps = [Depends(self.require_admin)] if self.require_admin else []

        self.router.add_api_route(
            "/categories",
            self.list_categories,
            methods=["GET"],
            response_model=list[CategoryResponseDTO],
            dependencies=deps,
        )
        self.router.add_api_route(
            "/categories",
            self.create_category,
            methods=["POST"],
            response_model=CategoryResponseDTO,
            status_code=status.HTTP_201_CREATED,
            dependencies=deps,
        )
        self.router.add_api_route(
            "/categories/{category_id}",
            self.update_category,
            methods=["PUT"],
            response_model=CategoryResponseDTO,
            dependencies=deps,
        )
        self.router.add_api_route(
            "/categories/{category_id}/deactivate",
            self.deactivate_category,
            methods=["PATCH"],
            response_model=CategoryResponseDTO,
            dependencies=deps,
        )
        self.router.add_api_route(
            "/users",
            self.list_users,
            methods=["GET"],
            response_model=list[UserSummaryDTO],
            dependencies=deps,
        )
        change_role_handler = self.change_user_role
        if self.require_admin:
            def change_user_role_with_auth(
                user_id: int,
                payload: UserRoleUpdateDTO,
                current_admin: UserSummaryDTO = Depends(self.require_admin),
            ):
                return self.change_user_role(
                    user_id=user_id, payload=payload, current_admin=current_admin
                )
            change_role_handler = change_user_role_with_auth

        self.router.add_api_route(
            "/users/{user_id}/role",
            change_role_handler,
            methods=["PATCH"],
            response_model=UserSummaryDTO,
            dependencies=deps,
        )
        self.router.add_api_route(
            "/events",
            self.list_events,
            methods=["GET"],
            response_model=list[EventSummaryDTO],
            dependencies=deps,
        )
        self.router.add_api_route(
            "/activity",
            self.get_activity,
            methods=["GET"],
            response_model=list[ActivityDTO],
            dependencies=deps,
        )
        self.router.add_api_route(
            "/reports",
            self.generate_report,
            methods=["GET"],
            response_model=ReportSummaryDTO,
            dependencies=deps,
        )
        self.router.add_api_route(
            "/reports/export",
            self.export_report,
            methods=["GET"],
            dependencies=deps,
        )

    def list_categories(self, only_active: bool = False):
        return self.service.list_categories(only_active=only_active)

    def create_category(self, payload: CategoryCreateDTO):
        try:
            return self.service.create_category(
                name=payload.name, description=payload.description
            )
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )
        except ConflictError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail=str(exc)
            )

    def update_category(self, category_id: int, payload: CategoryUpdateDTO):
        try:
            return self.service.update_category(
                category_id, payload.name, payload.description, payload.is_active
            )
        except NotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
            )
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )
        except ConflictError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail=str(exc)
            )

    def deactivate_category(self, category_id: int):
        try:
            return self.service.deactivate_category(category_id)
        except NotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
            )

    def list_users(self):
        return self.service.list_users()

    def change_user_role(
        self,
        user_id: int,
        payload: UserRoleUpdateDTO,
        current_admin: UserSummaryDTO | None = None,
    ):
        current_admin_id = current_admin.id if current_admin else None
        try:
            return self.service.change_user_role(
                user_id=user_id,
                role_id=payload.role_id,
                current_admin_id=current_admin_id,
            )
        except NotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
            )
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )

    def list_events(self, filters: ReportFilterDTO = Depends(get_report_filters)):
        try:
            return self.service.list_events(filters=filters)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )

    def get_activity(self, filters: ReportFilterDTO = Depends(get_report_filters)):
        try:
            return self.service.get_activity(filters=filters)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )

    def generate_report(
        self, filters: ReportFilterDTO = Depends(get_report_filters)
    ):
        try:
            return self.service.build_report(filters=filters)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )

    def export_report(
        self,
        format: ReportFormat = ReportFormat.CSV,
        filters: ReportFilterDTO = Depends(get_report_filters),
    ):
        try:
            content = self.service.export_report(filters=filters, format=format)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="report.csv"'},
        )
