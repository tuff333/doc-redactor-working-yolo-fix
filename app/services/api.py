from flask import Blueprint, jsonify, request, current_app
import os

from ..database import get_conn
from .redaction import perform_redaction
from .ocr import ocr_pdf
from .history import log_action
from .suggestions import get_pdf_redaction_suggestions
from .settings import load_settings

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/redact_boxes/<int:doc_id>", methods=["POST"])
def api_redact_boxes(doc_id):
    """
    Accept redaction boxes from the frontend and apply real redaction.

    If allow_redacted_output = True:
        → Save redacted PDF to disk and return filename.

    If allow_redacted_output = False:
        → Return PDF as a downloadable file (no saving to disk).
    """
    settings = load_settings()

    data = request.get_json() or {}
    boxes_by_page_raw = data.get("boxes_by_page", {})

    # Convert keys to int
    boxes_by_page = {}
    for k, v in boxes_by_page_raw.items():
        try:
            page_num = int(k)
        except ValueError:
            continue
        boxes_by_page[page_num] = v

    # Get document
    with get_conn() as conn:
        row = conn.execute(
            "SELECT filename FROM documents WHERE id=?", (doc_id,)
        ).fetchone()

    if not row:
        return jsonify({"success": False, "error": "Document not found"}), 404

    source_pdf = os.path.join(current_app.config["UPLOAD_FOLDER"], row["filename"])

    # If saving output is allowed → normal behavior
    if settings.get("allow_redacted_output", True):
        redacted_name, _ = perform_redaction(doc_id, source_pdf, boxes_by_page)
        return jsonify({"success": True, "redacted_file": redacted_name})

    # Otherwise → return PDF as a download (no saving to disk)
    import fitz
    from io import BytesIO

    doc = fitz.open(source_pdf)

    # Apply redactions in-memory
    for page_num, boxes in boxes_by_page.items():
        if page_num < 1 or page_num > len(doc):
            continue

        page = doc[page_num - 1]
        page_rect = page.rect

        for box in boxes:
            x = float(box["x"])
            y = float(box["y"])
            w = float(box["width"])
            h = float(box["height"])
            img_w = float(box["img_width"])
            img_h = float(box["img_height"])

            if img_w <= 0 or img_h <= 0:
                continue

            # Normalize
            x0_norm = x / img_w
            y0_norm = y / img_h
            x1_norm = (x + w) / img_w
            y1_norm = (y + h) / img_h

            # Direct mapping (PyMuPDF uses top-left origin)
            x0_pdf = page_rect.x0 + x0_norm * page_rect.width
            x1_pdf = page_rect.x0 + x1_norm * page_rect.width
            y0_pdf = page_rect.y0 + y0_norm * page_rect.height
            y1_pdf = page_rect.y0 + y1_norm * page_rect.height

            red_rect = fitz.Rect(x0_pdf, y0_pdf, x1_pdf, y1_pdf)
            page.draw_rect(red_rect, color=(0, 0, 0), fill=(0, 0, 0))

    # Save to memory buffer
    buffer = BytesIO()
    doc.save(buffer)
    doc.close()
    buffer.seek(0)

    # Return as downloadable file
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="Redacted.pdf"
    )


@api_bp.route("/ocr/<int:doc_id>", methods=["POST"])
def api_ocr_document(doc_id):
    """
    Run OCR on a document and store the text.
    """
    with get_conn() as conn:
        row = conn.execute(
            "SELECT filename FROM documents WHERE id=?", (doc_id,)
        ).fetchone()

    if not row:
        return jsonify({"success": False, "error": "Document not found"}), 404

    source_pdf = os.path.join(current_app.config["UPLOAD_FOLDER"], row["filename"])

    text, text_path = ocr_pdf(source_pdf)
    log_action(doc_id, "ocr", f"OCR text saved to {os.path.basename(text_path)}")

    return jsonify({"success": True, "text_path": os.path.basename(text_path)})


@api_bp.route("/search/<int:doc_id>", methods=["GET"])
def api_search_ocr(doc_id):
    """
    Search inside OCR text for a given query.
    """
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"success": False, "error": "Missing query"}), 400

    with get_conn() as conn:
        row = conn.execute(
            "SELECT filename FROM documents WHERE id=?", (doc_id,)
        ).fetchone()

    if not row:
        return jsonify({"success": False, "error": "Document not found"}), 404

    base = os.path.splitext(row["filename"])[0]
    ocr_dir = os.path.join(current_app.config["OUTPUT_FOLDER"], "ocr")
    text_path = os.path.join(ocr_dir, f"{base}.txt")

    if not os.path.exists(text_path):
        return jsonify({"success": False, "error": "No OCR text found"}), 404

    with open(text_path, "r", encoding="utf-8") as f:
        text = f.read()

    lines = text.splitlines()
    matches = [line for line in lines if query.lower() in line.lower()]

    return jsonify({"success": True, "matches": matches})


@api_bp.route("/suggestions/<int:doc_id>", methods=["GET"])
def api_redaction_suggestions(doc_id):
    """
    Return YOLO-based redaction suggestions for a document.
    """
    from app.services.suggestions import get_suggestions

    suggestions = get_suggestions(doc_id)

    return jsonify({"success": True, "suggestions": suggestions})
