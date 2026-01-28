"""
Redactor Routes
================

This module handles:
- Uploading PDFs (with settings-based upload blocking)
- Listing documents
- Viewing a document (thumbnails + viewer)
- Serving rendered page images
- Closing a document workspace session

This file does NOT perform redaction or OCR directly.
Those actions are handled by API endpoints in services/api.py.
"""

import os
from datetime import datetime
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    current_app,
    send_file
)

from ..database import get_conn
from ..storage import save_upload
from ..state.workspace import open_document, close_document
from ..services.history import log_action
from ..services.pdf import get_page_count, render_pages_to_images
from ..services.settings import load_settings


# Blueprint registration
redactor_bp = Blueprint("redactor", __name__, url_prefix="/redactor")


# ------------------------------------------------------------
#  UPLOAD ROUTE (RESPECTS SETTINGS)
# ------------------------------------------------------------
@redactor_bp.route("/upload", methods=["GET", "POST"])
def upload():
    """
    Upload page: allows user to upload a PDF.
    Uploads can be disabled from Settings.
    """
    settings = load_settings()

    # If uploads are disabled, block the page
    if not settings.get("allow_uploads", True):
        return render_template(
            "redactor/upload.html",
            error="PDF uploads are currently disabled in Settings."
        )

    if request.method == "POST":
        file = request.files.get("file")

        if not file or file.filename == "":
            return render_template(
                "redactor/upload.html",
                error="Please select a PDF file to upload."
            )

        # Save file to uploads folder
        stored_name, full_path, original_name = save_upload(file)

        # Insert into database
        ts = datetime.now().isoformat(timespec="seconds")
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO documents(filename, original_name, uploaded_at)
                VALUES (?, ?, ?)
                """,
                (stored_name, original_name, ts),
            )
            conn.commit()

            # Retrieve new document ID
            doc_id = conn.execute(
                "SELECT id FROM documents WHERE filename=?",
                (stored_name,)
            ).fetchone()["id"]

        # Log upload
        log_action(doc_id, "upload", f"Uploaded {original_name}")

        # Redirect to viewer
        return redirect(url_for("redactor.viewer", doc_id=doc_id))

    return render_template("redactor/upload.html")


# ------------------------------------------------------------
#  DOCUMENT LIST
# ------------------------------------------------------------
@redactor_bp.route("/documents")
def documents():
    """
    List all uploaded documents.
    This loads the viewer template with no active document.
    """
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, filename, original_name, uploaded_at "
            "FROM documents ORDER BY id DESC"
        ).fetchall()

    return render_template(
        "redactor/viewer.html",
        documents=rows,
        active_doc=None,
        page_count=0
    )


# ------------------------------------------------------------
#  VIEWER ROUTE
# ------------------------------------------------------------
@redactor_bp.route("/viewer/<int:doc_id>")
def viewer(doc_id):
    """
    Viewer page for a specific document.
    Shows:
    - Thumbnails
    - Page viewer
    - OCR search
    - Redaction canvas
    - ML suggestions panel
    """
    with get_conn() as conn:
        doc = conn.execute(
            "SELECT id, filename, original_name, uploaded_at "
            "FROM documents WHERE id=?",
            (doc_id,)
        ).fetchone()

    if not doc:
        return "Document not found", 404

    # Mark document as open in workspace
    open_document(doc_id)

    # Count pages
    pdf_path = os.path.join(current_app.config["UPLOAD_FOLDER"], doc["filename"])
    page_count = get_page_count(pdf_path)

    return render_template(
        "redactor/viewer.html",
        documents=[doc],
        active_doc=doc,
        page_count=page_count,
    )


# ------------------------------------------------------------
#  PAGE IMAGE RENDERING
# ------------------------------------------------------------
@redactor_bp.route("/page_image/<int:doc_id>/<int:page>")
def page_image(doc_id, page):
    """
    Serve a rendered page image (PNG) for a given document and page number (1-based).
    Uses pdf2image via render_pages_to_images().
    """
    with get_conn() as conn:
        doc = conn.execute(
            "SELECT filename FROM documents WHERE id=?",
            (doc_id,)
        ).fetchone()

    if not doc:
        return "Document not found", 404

    pdf_path = os.path.join(current_app.config["UPLOAD_FOLDER"], doc["filename"])

    # Render all pages (in real production, caching is recommended)
    images = render_pages_to_images(pdf_path, dpi=120)

    if page < 1 or page > len(images):
        return "Page not found", 404

    return send_file(images[page - 1], mimetype="image/png")


# ------------------------------------------------------------
#  CLOSE DOCUMENT
# ------------------------------------------------------------
@redactor_bp.route("/close/<int:doc_id>")
def close(doc_id):
    """
    Close a document in the workspace.
    Removes temporary workspace state.
    """
    close_document(doc_id)
    return redirect(url_for("redactor.documents"))
