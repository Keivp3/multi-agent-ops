"""Task scheduler using APScheduler for cron-based and one-time tasks."""

from datetime import datetime
from typing import Any, Callable, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings


class Scheduler:
    """Manages scheduled task execution."""

    def __init__(self):
        self._scheduler = AsyncIOScheduler(timezone=settings.scheduler_timezone)
        self._jobs: dict[str, dict[str, Any]] = {}

    def start(self) -> None:
        """Start the scheduler."""
        if not self._scheduler.running:
            self._scheduler.start()

    def shutdown(self) -> None:
        """Shutdown the scheduler."""
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)

    def add_cron_job(self, job_id: str, func: Callable,
                     cron_expression: str,
                     args: Optional[list] = None,
                     kwargs: Optional[dict] = None,
                     name: Optional[str] = None) -> str:
        """Add a cron-triggered job.

        Args:
            job_id: Unique identifier for the job.
            func: The function to execute.
            cron_expression: Standard cron expression (e.g., "0 9 * * *").
            args: Positional arguments for the function.
            kwargs: Keyword arguments for the function.
            name: Human-readable job name.

        Returns:
            The job ID.
        """
        parts = cron_expression.strip().split()
        if len(parts) != 5:
            raise ValueError(f"Invalid cron expression: {cron_expression}")

        trigger = CronTrigger(
            minute=parts[0],
            hour=parts[1],
            day=parts[2],
            month=parts[3],
            day_of_week=parts[4],
            timezone=settings.scheduler_timezone,
        )

        self._scheduler.add_job(
            func,
            trigger=trigger,
            id=job_id,
            args=args or [],
            kwargs=kwargs or {},
            name=name or job_id,
            replace_existing=True,
        )

        self._jobs[job_id] = {
            "id": job_id,
            "name": name or job_id,
            "type": "cron",
            "expression": cron_expression,
            "created_at": datetime.utcnow(),
        }

        return job_id

    def add_interval_job(self, job_id: str, func: Callable,
                         interval_minutes: int,
                         args: Optional[list] = None,
                         kwargs: Optional[dict] = None,
                         name: Optional[str] = None) -> str:
        """Add an interval-triggered job."""
        trigger = IntervalTrigger(minutes=interval_minutes)

        self._scheduler.add_job(
            func,
            trigger=trigger,
            id=job_id,
            args=args or [],
            kwargs=kwargs or {},
            name=name or job_id,
            replace_existing=True,
        )

        self._jobs[job_id] = {
            "id": job_id,
            "name": name or job_id,
            "type": "interval",
            "interval_minutes": interval_minutes,
            "created_at": datetime.utcnow(),
        }

        return job_id

    def add_one_time_job(self, job_id: str, func: Callable,
                          run_date: datetime,
                          args: Optional[list] = None,
                          kwargs: Optional[dict] = None,
                          name: Optional[str] = None) -> str:
        """Add a one-time job scheduled for a specific date/time."""
        trigger = DateTrigger(run_date=run_date)

        self._scheduler.add_job(
            func,
            trigger=trigger,
            id=job_id,
            args=args or [],
            kwargs=kwargs or {},
            name=name or job_id,
            replace_existing=True,
        )

        self._jobs[job_id] = {
            "id": job_id,
            "name": name or job_id,
            "type": "one_time",
            "run_date": run_date.isoformat(),
            "created_at": datetime.utcnow(),
        }

        return job_id

    def remove_job(self, job_id: str) -> bool:
        """Remove a scheduled job."""
        try:
            self._scheduler.remove_job(job_id)
            self._jobs.pop(job_id, None)
            return True
        except Exception:
            return False

    def pause_job(self, job_id: str) -> bool:
        """Pause a scheduled job."""
        try:
            self._scheduler.pause_job(job_id)
            return True
        except Exception:
            return False

    def resume_job(self, job_id: str) -> bool:
        """Resume a paused job."""
        try:
            self._scheduler.resume_job(job_id)
            return True
        except Exception:
            return False

    def get_job(self, job_id: str) -> Optional[dict[str, Any]]:
        """Get job information."""
        return self._jobs.get(job_id)

    def list_jobs(self) -> list[dict[str, Any]]:
        """List all scheduled jobs."""
        return list(self._jobs.values())

    def is_running(self) -> bool:
        """Check if the scheduler is running."""
        return self._scheduler.running


# Global singleton
scheduler = Scheduler()
