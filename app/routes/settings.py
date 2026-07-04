from flask import Blueprint, request, jsonify
from ..database import get_db
from ..config import Config

bp = Blueprint("settings", __name__)


@bp.route("/api/settings")
def get_settings():
    db = get_db()
    rows = db.execute("SELECT key, value FROM settings").fetchall()
    db.close()

    settings = {r["key"]: r["value"] for r in rows}

    # Merge with env config
    settings.setdefault("model_path", Config.MODEL_PATH)
    settings.setdefault("max_concurrent", str(Config.MAX_CONCURRENT))
    settings.setdefault("max_workers", str(Config.MAX_WORKERS))
    settings.setdefault("hf_token_set", "true" if Config.HF_TOKEN else "false")

    return jsonify(settings)


@bp.route("/api/settings", methods=["PUT"])
def update_settings():
    data = request.get_json()
    db = get_db()

    for key, value in data.items():
        db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, str(value)),
        )

    db.commit()
    db.close()

    return jsonify({"status": "updated"})


@bp.route("/api/settings/hf-token", methods=["POST"])
def set_hf_token():
    """Set HF token for gated model access."""
    data = request.get_json()
    token = data.get("token")
    if not token:
        return jsonify({"error": "token is required"}), 400

    try:
        from huggingface_hub import login
        login(token=token)
    except Exception as e:
        return jsonify({"error": f"invalid token: {e}"}), 400

    db = get_db()
    db.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        ("hf_token_set", "true"),
    )
    db.commit()
    db.close()

    return jsonify({"status": "authenticated"})
