from flask import Blueprint, jsonify

system_bp = Blueprint("system", __name__)


@system_bp.get("/")
def index():
    return jsonify(
        {
            "service": "REST API",
            "status": "ok",
            "endpoints": {
                "health": "/health",
                "holidays": "/holidays/",
                "items": "/items",
            },
        }
    ), 200


@system_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200
