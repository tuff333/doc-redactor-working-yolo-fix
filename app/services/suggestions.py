"""
suggestions.py
------------------------------------
YOLO-based redaction suggestions service.

This version FIXES the frontend integration by:
- Loading page images from the correct folder (OUTPUT_FOLDER/temp)
- Matching the filename pattern created by render_pages_to_images()
- Running YOLO on each page image
- Grouping results into the structure expected by the frontend UI:
    [
        {
            "label": "SENSITIVE",
            "value": "Detected SENSITIVE",
            "pages": [
                {
                    "page": 1,
                    "boxes": [ ... ]
                }
            ]
        }
    ]

This file replaces the old text-based suggestion system.
"""

import os
from pathlib import Path
from fastapi import APIRouter
from flask import current_app

from app.services.ml_yolo import YoloRedactor
from app.database import get_conn

router = APIRouter()


# ============================================================
#  MAIN ENDPOINT USED BY FRONTEND
#  /api/suggestions/<doc_id>
# ============================================================
@router.get("/api/suggestions/{doc_id}")
def get_suggestions(doc_id: int):
    """
    Returns YOLO-based redaction suggestions grouped for the frontend.
    """

    # --------------------------------------------------------
    # 1. Lookup PDF filename from database
    # --------------------------------------------------------
    with get_conn() as conn:
        row = conn.execute(
            "SELECT filename FROM documents WHERE id=?", (doc_id,)
        ).fetchone()

    if not row:
        return {"success": True, "suggestions": []}

    filename = row["filename"]
    base_name = os.path.splitext(filename)[0]

    # --------------------------------------------------------
    # 2. Locate rendered page images
    #    render_pages_to_images() saves here:
    #    OUTPUT_FOLDER/temp/<base>_page_1.png
    # --------------------------------------------------------
    temp_dir = Path(current_app.config["OUTPUT_FOLDER"]) / "temp"

    # Example pattern: invoice_page_1.png, invoice_page_2.png
    page_images = sorted(temp_dir.glob(f"{base_name}_page_*.png"))

    if not page_images:
        return {"success": True, "suggestions": []}

    # --------------------------------------------------------
    # 3. Run YOLO on each page image
    # --------------------------------------------------------
    yolo = YoloRedactor()
    raw_boxes = []

    for page_index, page_image in enumerate(page_images, start=1):
        detections = yolo.detect_on_image(str(page_image))

        for d in detections:
            d["page"] = page_index
            raw_boxes.append(d)

    # --------------------------------------------------------
    # 4. GROUPING LOGIC FOR FRONTEND
    #
    # The frontend expects:
    # [
    #   {
    #     "label": "SENSITIVE",
    #     "value": "Detected SENSITIVE",
    #     "pages": [
    #       { "page": 1, "boxes": [ ... ] }
    #     ]
    #   }
    # ]
    # --------------------------------------------------------
    grouped = {}

    for box in raw_boxes:
        label = box["label"]

        # Create group if not exists
        if label not in grouped:
            grouped[label] = {
                "label": label,
                "value": f"Detected {label}",
                "pages": {}
            }

        page = box["page"]

        # Create page entry if not exists
        if page not in grouped[label]["pages"]:
            grouped[label]["pages"][page] = {
                "page": page,
                "boxes": []
            }

        # Add box to page
        grouped[label]["pages"][page]["boxes"].append({
            "x": box["x"],
            "y": box["y"],
            "width": box["width"],
            "height": box["height"],
            "confidence": box["confidence"],
            "auto_redact": box["auto_redact"],
            "color": box["color"]
        })

    # Convert pages dict → list
    final_groups = []
    for label, group in grouped.items():
        group["pages"] = list(group["pages"].values())
        final_groups.append(group)

    return {"success": True, "suggestions": final_groups}


# ============================================================
#  BACKWARDS COMPATIBILITY
#  Older code calls get_pdf_redaction_suggestions(pdf_path)
# ============================================================
def get_pdf_redaction_suggestions(pdf_path: str):
    """
    Older API expects this function signature.
    We extract doc_id from filename and call get_suggestions().
    """
    try:
        doc_id = int(Path(pdf_path).stem)
    except:
        return {"success": True, "suggestions": []}

    return get_suggestions(doc_id)
