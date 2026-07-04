from flask import Blueprint, request, jsonify
from ..database import get_db

bp = Blueprint("schedule", __name__)


@bp.route("/api/schedules")
def list_schedules():
    db = get_db()
    rows = db.execute("SELECT * FROM schedules ORDER BY created_at DESC").fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@bp.route("/api/schedules", methods=["POST"])
def create_schedule():
    data = request.get_json()
    repo_id = data.get("repo_id")
    cron_expression = data.get("cron_expression")
    if not repo_id or not cron_expression:
        return jsonify({"error": "repo_id and cron_expression required"}), 400

    db = get_db()
    cursor = db.execute(
        "INSERT INTO schedules (repo_id, cron_expression) VALUES (?, ?)",
        (repo_id, cron_expression),
    )
    db.commit()
    schedule_id = cursor.lastrowid
    db.close()

    return jsonify({"id": schedule_id, "repo_id": repo_id, "cron_expression": cron_expression})


@bp.route("/api/schedules/<int:schedule_id>", methods=["PUT"])
def update_schedule(schedule_id):
    data = request.get_json()
    db = get_db()

    if "enabled" in data:
        db.execute(
            "UPDATE schedules SET enabled=? WHERE id=?",
            (1 if data["enabled"] else 0, schedule_id),
        )
    if "cron_expression" in data:
        db.execute(
            "UPDATE schedules SET cron_expression=? WHERE id=?",
            (data["cron_expression"], schedule_id),
        )

    db.commit()
    db.close()
    return jsonify({"status": "updated"})


@bp.route("/api/schedules/<int:schedule_id>", methods=["DELETE"])
def delete_schedule(schedule_id):
    db = get_db()
    db.execute("DELETE FROM schedules WHERE id=?", (schedule_id,))
    db.commit()
    db.close()
    return jsonify({"status": "deleted"})
