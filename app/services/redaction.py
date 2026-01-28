"""
Real PDF redaction using PyMuPDF (fitz).

Supports TWO types of boxes:

1. Manual UI boxes:
   {
       "x": ..., "y": ..., "width": ..., "height": ...,
       "img_width": ..., "img_height": ...
   }
   → These are in IMAGE coordinates and must be scaled.

2. Model-generated boxes:
   {
       "x": ..., "y": ..., "width": ..., "height": ...,
       "page": ...
   }
   → These are ALREADY in PDF coordinates (no scaling needed).
"""

import os
from typing import List, Dict
import fitz  # PyMuPDF

from ..storage import get_output_path
from .history import log_action


def apply_redactions(pdf_path: str, boxes_by_page: Dict[int, List[dict]]):
    """
    Apply redaction boxes to the PDF.

    boxes_by_page:
        {
            1: [ {x, y, width, height, img_width?, img_height?}, ... ],
            2: [ ... ],
            ...
        }
    """
    doc = fitz.open(pdf_path)

    for page_num, boxes in boxes_by_page.items():
        if page_num < 1 or page_num > len(doc):
            continue

        page = doc[page_num - 1]
        page_rect = page.rect  # PyMuPDF rect: x0,y0,x1,y1

        for box in boxes:
            x = float(box["x"])
            y = float(box["y"])
            w = float(box["width"])
            h = float(box["height"])

            # ---------------------------------------------------------
            # CASE 1: MODEL-GENERATED BOXES (already in PDF coordinates)
            # ---------------------------------------------------------
            if "img_width" not in box:
                x0_pdf = x
                y0_pdf = y
                x1_pdf = x + w
                y1_pdf = y + h

            # ---------------------------------------------------------
            # CASE 2: MANUAL UI BOXES (image coordinates → scale)
            # ---------------------------------------------------------
            else:
                img_w = float(box["img_width"])
                img_h = float(box["img_height"])

                if img_w <= 0 or img_h <= 0:
                    continue

                # Normalize to [0,1]
                x0_norm = x / img_w
                y0_norm = y / img_h
                x1_norm = (x + w) / img_w
                y1_norm = (y + h) / img_h

                # Map to PDF coordinates
                x0_pdf = page_rect.x0 + x0_norm * page_rect.width
                x1_pdf = page_rect.x0 + x1_norm * page_rect.width
                y0_pdf = page_rect.y0 + y0_norm * page_rect.height
                y1_pdf = page_rect.y0 + y1_norm * page_rect.height

            # Draw the redaction rectangle
            red_rect = fitz.Rect(x0_pdf, y0_pdf, x1_pdf, y1_pdf)
            page.draw_rect(red_rect, color=(0, 0, 0), fill=(0, 0, 0))

    # Save redacted PDF
    base_name = os.path.basename(pdf_path)
    name, ext = os.path.splitext(base_name)
    redacted_name = f"{name}_Redacted{ext}"
    redacted_path = get_output_path("redactions", redacted_name)

    doc.save(redacted_path)
    doc.close()

    return redacted_name, redacted_path


def perform_redaction(document_id: int, source_pdf: str, boxes_by_page: Dict[int, List[dict]]):
    """
    Wrapper used by API: apply redactions and log.
    """
    redacted_name, redacted_path = apply_redactions(source_pdf, boxes_by_page)
    log_action(document_id, "redact", f"Redacted file: {redacted_name}")
    return redacted_name, redacted_path
