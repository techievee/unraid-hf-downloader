from flask import Blueprint, request, jsonify
from huggingface_hub import list_models

bp = Blueprint("search", __name__)


@bp.route("/api/models")
def search_models():
    q = request.args.get("q", "")
    limit = min(request.args.get("limit", 25, type=int), 100)
    sort = request.args.get("sort", "downloads")
    pipeline = request.args.get("pipeline", "")

    try:
        models = list_models(
            search=q,
            sort=sort,
            direction=-1,
            limit=limit,
            pipeline_tag=pipeline if pipeline else None,
        )
        results = []
        for m in models:
            results.append({
                "id": m.id,
                "modelId": m.id,
                "authors": getattr(m, "authors", []),
                "downloads": m.downloads,
                "likes": m.likes,
                "tags": m.tags,
                "pipeline_tag": getattr(m, "pipeline_tag", None),
                "private": m.private,
                "createdAt": str(m.created_at) if m.created_at else "",
                "lastModified": str(m.last_modified) if m.last_modified else "",
            })
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
