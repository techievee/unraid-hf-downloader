from flask import Blueprint, request, jsonify, current_app
from ..database import get_db

bp = Blueprint("downloads", __name__)


@bp.route("/api/downloads")
def list_downloads():
    db = get_db()
    rows = db.execute("SELECT * FROM downloads ORDER BY created_at DESC").fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@bp.route("/api/downloads", methods=["POST"])
def create_download():
    data = request.get_json()
    repo_id = data.get("repo_id")
    if not repo_id:
        return jsonify({"error": "repo_id is required"}), 400

    download_queue = current_app.extensions.get("download_queue")
    if download_queue:
        download_id = download_queue.submit(repo_id)
        return jsonify({"download_id": download_id, "repo_id": repo_id})

    db = get_db()
    import uuid
    download_id = str(uuid.uuid4())[:8]
    db.execute(
        "INSERT INTO downloads (id, repo_id, status) VALUES (?, ?, ?)",
        (download_id, repo_id, "queued"),
    )
    db.commit()
    db.close()

    return jsonify({"download_id": download_id, "repo_id": repo_id})


@bp.route("/api/downloads/<download_id>", methods=["DELETE"])
def delete_download(download_id):
    db = get_db()
    row = db.execute("SELECT * FROM downloads WHERE id=?", (download_id,)).fetchone()
    if not row:
        return jsonify({"error": "not found"}), 404

    if row["status"] in ("active", "queued"):
        return jsonify({"error": "cannot delete active download, cancel first"}), 400

    import shutil
    import os
    path = row.get("target_path")
    if path and os.path.exists(path):
        shutil.rmtree(path)

    db.execute("DELETE FROM downloads WHERE id=?", (download_id,))
    db.commit()
    db.close()

    return jsonify({"status": "deleted"})


@bp.route("/api/downloads/<download_id>/cancel", methods=["POST"])
def cancel_download(download_id):
    db = get_db()
    db.execute(
        "UPDATE downloads SET status='cancelled', updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (download_id,)
    )
    db.commit()
    db.close()
    return jsonify({"status": "cancelled"})
