import os
from flask import Blueprint, request, jsonify, send_file, current_app
from ..config import Config

bp = Blueprint("browser", __name__)


@bp.route("/api/files")
def list_files():
    path = request.args.get("path", Config.MODEL_PATH)
    # Security: only allow browsing under MODEL_PATH
    real_path = os.path.realpath(path)
    real_base = os.path.realpath(Config.MODEL_PATH)
    if not real_path.startswith(real_base):
        return jsonify({"error": "access denied"}), 403

    if not os.path.exists(real_path):
        return jsonify({"error": "path not found"}), 404

    items = []
    try:
        for entry in os.scandir(real_path):
            stat = entry.stat()
            items.append({
                "name": entry.name,
                "path": entry.path,
                "is_dir": entry.is_dir(),
                "size": stat.st_size if not entry.is_dir() else None,
                "modified": stat.st_mtime,
            })
    except PermissionError:
        return jsonify({"error": "permission denied"}), 403

    # Sort directories first, then by name
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))

    return jsonify({
        "path": path,
        "parent": os.path.dirname(path) if path != Config.MODEL_PATH else None,
        "items": items,
    })


@bp.route("/api/files/info")
def file_info():
    path = request.args.get("path", "")
    real_path = os.path.realpath(path)
    real_base = os.path.realpath(Config.MODEL_PATH)

    if not real_path.startswith(real_base):
        return jsonify({"error": "access denied"}), 403

    if not os.path.exists(real_path):
        return jsonify({"error": "not found"}), 404

    stat = os.stat(real_path)
    total_size = 0
    file_count = 0

    if os.path.isdir(real_path):
        for dirpath, dirnames, filenames in os.walk(real_path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                try:
                    total_size += os.path.getsize(fp)
                    file_count += 1
                except (OSError, FileNotFoundError):
                    pass

    return jsonify({
        "path": path,
        "is_dir": os.path.isdir(real_path),
        "size": total_size,
        "file_count": file_count,
    })
