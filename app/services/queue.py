import uuid
import threading
import logging
import queue
from concurrent.futures import ThreadPoolExecutor
from .downloader import DownloadWorker
from ..database import get_db

logger = logging.getLogger("hf-downloader")


class DownloadQueue:
    def __init__(self, config):
        self.config = config
        self.executor = ThreadPoolExecutor(max_workers=config["MAX_CONCURRENT"])
        self.active_downloads = {}  # download_id -> future
        self.sse_queues = {}  # download_id -> queue.Queue for SSE
        self.lock = threading.Lock()
        self.hf_token = config.get("HF_TOKEN", "")

    def submit(self, repo_id, target_dir=None):
        download_id = str(uuid.uuid4())[:8]
        if target_dir is None:
            target_dir = repo_id.replace("/", "--")

        db = get_db()
        db.execute(
            "INSERT INTO downloads (id, repo_id, status, target_path) VALUES (?, ?, ?, ?)",
            (download_id, repo_id, "active", f"/models/{target_dir}")
        )
        db.commit()
        db.close()

        progress_q = queue.Queue()
        with self.lock:
            self.sse_queues[download_id] = progress_q

        worker = DownloadWorker(
            download_id=download_id,
            repo_id=repo_id,
            target_dir=target_dir,
            progress_queue=progress_q,
            hf_token=self.hf_token,
        )

        future = self.executor.submit(worker.run)
        with self.lock:
            self.active_downloads[download_id] = future

        # Monitor thread for SSE pushing
        monitor = threading.Thread(target=self._monitor, args=(download_id, progress_q))
        monitor.daemon = True
        monitor.start()

        return download_id

    def _monitor(self, download_id, progress_q):
        while True:
            try:
                event = progress_q.get(timeout=1)
                event_type = event.get("type")

                db = get_db()
                if event_type == "completed":
                    db.execute(
                        "UPDATE downloads SET status='completed', progress_pct=100, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        (download_id,)
                    )
                elif event_type == "error":
                    db.execute(
                        "UPDATE downloads SET status='failed', error_message=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        (event.get("message"), download_id)
                    )
                db.commit()
                db.close()

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                break

    def list_downloads(self):
        db = get_db()
        rows = db.execute(
            "SELECT * FROM downloads ORDER BY created_at DESC"
        ).fetchall()
        db.close()
        return [dict(r) for r in rows]

    def cancel_download(self, download_id):
        db = get_db()
        db.execute(
            "UPDATE downloads SET status='cancelled', updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (download_id,)
        )
        db.commit()
        db.close()

    def delete_download(self, download_id):
        import shutil
        db = get_db()
        row = db.execute("SELECT target_path FROM downloads WHERE id=?", (download_id,)).fetchone()
        if row and row["target_path"]:
            path = row["target_path"]
            if os.path.exists(path):
                shutil.rmtree(path)
        db.execute("DELETE FROM downloads WHERE id=?", (download_id,))
        db.commit()
        db.close()
