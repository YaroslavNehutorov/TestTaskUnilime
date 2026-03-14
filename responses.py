from typing import Any

from flask import jsonify


def success_response(data: Any, status: int = 200):
    return jsonify({"status": "ok", "data": data}), status


def error_response(message: str, status: int = 400):
    return jsonify({"status": "error", "error": message}), status
