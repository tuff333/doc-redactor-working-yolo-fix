"""
OCR service.

- Convert PDF pages to images
- Run OCR on each page
- Return combined text
"""
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

from typing import List
import os
from flask import current_app
from PIL import Image
from .pdf import render_pages_to_images


from typing import List
import os
from flask import current_app
import pytesseract
from PIL import Image
from .pdf import render_pages_to_images


def ocr_image(image_path: str, lang: str = "eng") -> str:
    """
    Run OCR on a single image file and return extracted text.
    """
    img = Image.open(image_path)
    text = pytesseract.image_to_string(img, lang=lang)
    return text


def ocr_pdf(pdf_path: str, lang: str = "eng") -> str:
    """
    Run OCR on all pages of a PDF and return combined text.
    """
    image_paths = render_pages_to_images(pdf_path, dpi=200)
    parts: List[str] = []

    for p in image_paths:
        parts.append(ocr_image(p, lang=lang))

    full_text = "\n".join(parts)

    # Optionally save OCR text alongside PDF
    base = os.path.splitext(os.path.basename(pdf_path))[0]
    ocr_dir = os.path.join(current_app.config["OUTPUT_FOLDER"], "ocr")
    os.makedirs(ocr_dir, exist_ok=True)
    text_path = os.path.join(ocr_dir, f"{base}.txt")

    with open(text_path, "w", encoding="utf-8") as f:
        f.write(full_text)

    return full_text, text_path
