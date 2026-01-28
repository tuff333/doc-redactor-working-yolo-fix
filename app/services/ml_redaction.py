import spacy
import fitz
from typing import List, Dict

# Load the trained model
NLP_MODEL_PATH = r"C:\projects\redactor\app\redaction_model\model-best"
nlp = spacy.load(NLP_MODEL_PATH)


def get_redaction_suggestions_for_pdf(pdf_path: str) -> List[dict]:
    """
    Runs spaCy NER on each page's extracted text and maps text spans to bounding boxes.
    Returns suggestions in the format expected by the viewer.
    """

    doc = fitz.open(pdf_path)
    suggestions = {}

    for page_index, page in enumerate(doc):
        text_page = page.get_text("words")  # list of [x0, y0, x1, y1, word, block_no, line_no, word_no]
        full_text = " ".join([w[4] for w in text_page])

        if not full_text.strip():
            continue

        spacy_doc = nlp(full_text)

        for ent in spacy_doc.ents:
            if ent.label_ != "SENSITIVE":
                continue

            ent_text = ent.text.strip()
            if not ent_text:
                continue

            # Find bounding boxes for this entity
            boxes = []
            ent_words = ent_text.split()

            i = 0
            while i < len(text_page):
                word = text_page[i][4]
                if word == ent_words[0]:
                    match = True
                    for j in range(1, len(ent_words)):
                        if i + j >= len(text_page) or text_page[i + j][4] != ent_words[j]:
                            match = False
                            break
                    if match:
                        x0, y0, x1, y1 = text_page[i][0], text_page[i][1], text_page[i + len(ent_words) - 1][2], text_page[i + len(ent_words) - 1][3]
                        boxes.append({
                            "x": float(x0),
                            "y": float(y0),
                            "width": float(x1 - x0),
                            "height": float(y1 - y0),
                            "page": page_index + 1
                        })
                        i += len(ent_words)
                        continue
                i += 1

            if not boxes:
                continue

            if ent_text not in suggestions:
                suggestions[ent_text] = {
                    "label": "SENSITIVE",
                    "value": ent_text,
                    "pages": {}
                }

            if page_index + 1 not in suggestions[ent_text]["pages"]:
                suggestions[ent_text]["pages"][page_index + 1] = []

            suggestions[ent_text]["pages"][page_index + 1].extend(boxes)

    final_list = []
    for value, data in suggestions.items():
        pages_list = []
        for page_num, boxes in data["pages"].items():
            pages_list.append({
                "page": page_num,
                "boxes": boxes
            })

        final_list.append({
            "label": data["label"],
            "value": data["value"],
            "pages": pages_list
        })

    return final_list
