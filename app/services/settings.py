import json
import os
from flask import Blueprint, current_app, jsonify, request, render_template

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


def get_settings_path():
    """
    Return the path to settings.json in the project root.
    """
    base_dir = current_app.config["BASE_DIR"]
    return os.path.join(base_dir, "settings.json")


def load_settings():
    """
    Load settings from settings.json.
    If file is missing or invalid, return defaults.
    """
    path = get_settings_path()
    if not os.path.exists(path):
        return {
            "app_name": "Redactor – PDF Automation & OCR Suite",
            "default_ocr_language": "eng",
            "default_redaction_color": "#000000",
            "keep_temp_files": False,
            "allow_uploads": True,
            "allow_redacted_output": True,
        }

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure new keys exist even if old file
    data.setdefault("app_name", "Redactor – PDF Automation & OCR Suite")
    data.setdefault("default_ocr_language", "eng")
    data.setdefault("default_redaction_color", "#000000")
    data.setdefault("keep_temp_files", False)
    data.setdefault("allow_uploads", True)
    data.setdefault("allow_redacted_output", True)

    return data


def save_settings(data: dict):
    """
    Save settings to settings.json.
    """
    path = get_settings_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


@settings_bp.route("/", methods=["GET"])
def settings_page():
    """
    Render the settings UI page.
    """
    settings = load_settings()
    return render_template("settings.html", settings=settings)


@settings_bp.route("/api", methods=["GET", "POST"])
def settings_api():
    """
    GET: return settings as JSON.
    POST: update settings from JSON body.
    """
    if request.method == "GET":
        return jsonify(load_settings())

    data = request.get_json() or {}
    # Normalize booleans
    data["keep_temp_files"] = bool(data.get("keep_temp_files", False))
    data["allow_uploads"] = bool(data.get("allow_uploads", True))
    data["allow_redacted_output"] = bool(data.get("allow_redacted_output", True))

    save_settings(data)
    return jsonify({"success": True})
