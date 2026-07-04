from flask import Blueprint, Response, stream_with_context, current_app
import json
import time
from ..database import get_db

bp = Blueprint("progress", __name__)


@bp.route("/api/progress")
def progress_stream():
    """SSE endpoint that streams download progress events."""

    def event_stream():
        while True:
            try:
                db = get_db()
                active = db.execute(
                    "SELECT id, repo_id, status, progress_pct FROM downloads WHERE status='active'"
                ).fetchall()
                db.close()

                for d in active:
                    event = {
                        "id": d["id"],
                        "repo_id": d["repo_id"],
                        "status": d["status"],
                        "progress_pct": d["progress_pct"],
                    }
                    yield f"event: progress\ndata: {json.dumps(event)}\n\n"

                changed = db.execute(
                    "SELECT id, repo_id, status, error_message FROM downloads WHERE updated_at > datetime('now', '-60 seconds')"
                ).fetchall()
                db.close()

                for c in changed:
                    event = {
                        "id": c["id"],
                        "repo_id": c["repo_id"],
                        "status": c["status"],
                    }
                    if c.get("error_message"):
                        event["message"] = c["error_message"]
                    yield f"event: status\ndata: {json.dumps(event)}\n\n"
            except Exception as e:
                yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"

            time.sleep(2)

    return Response(
        stream_with_context(event_stream()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
