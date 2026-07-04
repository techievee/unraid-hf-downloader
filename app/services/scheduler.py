import logging
from apscheduler.schedulers.background import BackgroundScheduler
from ..database import get_db

logger = logging.getLogger("hf-downloader")


class AppScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()

    def start(self):
        self.scheduler.add_job(self._check_schedules, "interval", minutes=1)
        self.scheduler.start()

    def _check_schedules(self):
        db = get_db()
        schedules = db.execute(
            "SELECT id, repo_id, cron_expression FROM schedules WHERE enabled = 1"
        ).fetchall()
        db.close()

        for sched in schedules:
            logger.info(f"Scheduled download triggered: {sched['repo_id']}")
