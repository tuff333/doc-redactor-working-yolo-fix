import os
from datetime import datetime
from flask import current_app
from .utils import safe_filename

def save_upload(file_storage):
    """
    Save an uploaded file into the uploads folder.
    Returns the stored filename and full path.
    """
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    original_name = file_storage.filename
    safe_name = safe_filename(original_name)

    # Prefix with timestamp to avoid collisions
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_name = f"{ts}_{safe_name}"
    full_path = os.path.join(upload_folder, final_name)

    file_storage.save(full_path)
    return final_name, full_path, original_name


def get_output_path(subfolder, filename):
    """
    Build a path inside the output folder (e.g. redactions, ocr, temp).
    """
    base = current_app.config["OUTPUT_FOLDER"]
    folder = os.path.join(base, subfolder)
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, filename)
