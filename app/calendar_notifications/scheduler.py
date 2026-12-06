from apscheduler.schedulers.background import BackgroundScheduler
from app.core.database import get_session_factory
from app.calendar_notifications.repositories import NotificationRepository
from app.calendar_notifications.services import NotificationService


class ReminderScheduler:
    def __init__(self):
        self._scheduler = BackgroundScheduler()

    def run_periodic_check(self) -> None:
        with get_session_factory()() as db:
            service = NotificationService(NotificationRepository(db))
            service.generate_upcoming_reminders(hours_before=24)

    def start(self) -> None:
        self._scheduler.add_job(
            self.run_periodic_check,
            trigger="interval",
            minutes=15,
            id="upcoming_reminders_job",
            replace_existing=True,
        )
        self._scheduler.start()

    def shutdown(self) -> None:
        self._scheduler.shutdown(wait=False)