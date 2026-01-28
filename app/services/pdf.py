"""
PDF utilities.

- Page count
- Thumbnails
- Page rendering to images
"""

import os
from typing import List
from PyPDF2 import PdfReader, PdfWriter
from pdf2image import convert_from_path
from flask import current_app


def get_page_count(pdf_path: str) -> int:
    """
    Return the number of pages in a PDF.
    """
    reader = PdfReader(pdf_path)
    return len(reader.pages)


def extract_pages(pdf_path: str, page_indices: List[int], output_path: str):
    """
    Extract specific pages from a PDF and save to output_path.
    page_indices are zero-based.
    """
    reader = PdfReader(pdf_path)
    writer = PdfWriter()

    for idx in page_indices:
        if 0 <= idx < len(reader.pages):
            writer.add_page(reader.pages[idx])

    with open(output_path, "wb") as f:
        writer.write(f)


def merge_pdfs(pdf_paths: List[str], output_path: str):
    """
    Merge multiple PDFs into a single file.
    """
    writer = PdfWriter()
    for path in pdf_paths:
        reader = PdfReader(path)
        for page in reader.pages:
            writer.add_page(page)

    with open(output_path, "wb") as f:
        writer.write(f)


def render_pages_to_images(pdf_path: str, dpi: int = 150) -> List[str]:
    """
    Render all pages of a PDF to images in the temp folder.
    Returns a list of image paths.
    """
    base_output = current_app.config["OUTPUT_FOLDER"]
    temp_dir = os.path.join(base_output, "temp")
    os.makedirs(temp_dir, exist_ok=True)

    images = convert_from_path(pdf_path, dpi=dpi)
    paths = []

    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    for i, img in enumerate(images, start=1):
        out_path = os.path.join(temp_dir, f"{base_name}_page_{i}.png")
        img.save(out_path, "PNG")
        paths.append(out_path)

    return paths
