import os
import logging
import queue
from huggingface_hub import snapshot_download, login
from ..config import Config

logger = logging.getLogger("hf-downloader")


class DownloadWorker:
    def __init__(self, download_id, repo_id, target_dir, progress_queue, hf_token=None):
        self.download_id = download_id
        self.repo_id = repo_id
        self.target_dir = os.path.join(Config.MODEL_PATH, target_dir)
        self.progress_queue = progress_queue
        self.hf_token = hf_token
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        if self.hf_token:
            try:
                login(token=self.hf_token)
            except Exception as e:
                logger.error(f"Login failed: {e}")
                self.progress_queue.put({
                    "download_id": self.download_id,
                    "type": "error",
                    "message": f"Authentication failed: {e}"
                })
                return

        os.makedirs(self.target_dir, exist_ok=True)

        class ProgressCallback:
            def __init__(self, inner):
                self.inner = inner
            def __call__(self, args):
                self.inner(args)
                if self._cancel:
                    from huggingface_hub.file_download import http_get
                    # Raising will abort the download

            @property
            def _cancel(self):
                return DownloadWorker._cancel_property

        try:
            local_dir = snapshot_download(
                repo_id=self.repo_id,
                local_dir=self.target_dir,
                resume_download=True,
                max_workers=Config.MAX_WORKERS,
            )
            self.progress_queue.put({
                "download_id": self.download_id,
                "type": "completed",
                "path": local_dir,
            })
        except Exception as e:
            logger.error(f"Download failed for {self.repo_id}: {e}")
            self.progress_queue.put({
                "download_id": self.download_id,
                "type": "error",
                "message": str(e),
            })
