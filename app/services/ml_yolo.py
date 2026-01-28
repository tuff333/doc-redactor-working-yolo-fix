"""
ml_yolo.py
------------------------------------
YOLO inference service.

- Loads your trained YOLO model (best.pt)
- Supports multi-class labels (NAME, EMAIL, PHONE, etc.)
- Applies confidence filtering
- Marks high-confidence boxes as auto-redactable
- Adds color hints per label
"""

from pathlib import Path
from typing import List, Dict, Any
from ultralytics import YOLO
from PIL import Image


# Path to your trained YOLO model
YOLO_MODEL_PATH = Path(
    r"C:\projects\redactor\yolo_models\sensitive_yolo\weights\best.pt"
)

# Class names in the order used during YOLO training.
# Right now your model is single-class ("SENSITIVE").
# When you retrain with more classes, update this list to match.
CLASS_NAMES = [
    "SENSITIVE",  # 0
    # "NAME",     # 1
    # "EMAIL",    # 2
    # "PHONE",    # 3
    # "ADDRESS",  # 4
]

# Color hints per label (frontend can use these directly)
LABEL_COLORS = {
    "SENSITIVE": "#FF0000",  # red
    "NAME": "#1E90FF",       # blue
    "EMAIL": "#32CD32",      # green
    "PHONE": "#FFA500",      # orange
    "ADDRESS": "#800080",    # purple
}


class YoloRedactor:
    """
    Wrapper around your trained YOLO model to produce
    redaction suggestions for a single image (PDF page).
    """

    def __init__(
        self,
        model_path: Path = YOLO_MODEL_PATH,
        conf_threshold: float = 0.35,
        auto_redact_threshold: float = 0.80,
    ):
        """
        :param conf_threshold: minimum confidence to include a box
        :param auto_redact_threshold: confidence above which we mark auto_redact=True
        """
        self.model_path = model_path
        self.conf_threshold = conf_threshold
        self.auto_redact_threshold = auto_redact_threshold
        self.model = YOLO(str(self.model_path))

    def detect_on_image(self, image_path: str) -> List[Dict[str, Any]]:
        """
        Run YOLO on a single image and return bounding boxes.

        Returns a list of dicts:
        [
            {
                "page": page_index,
                "x": int,
                "y": int,
                "width": int,
                "height": int,
                "confidence": float,
                "label": "SENSITIVE" | "EMAIL" | ...,
                "color": "#RRGGBB",
                "auto_redact": bool,
                "group_key": "page-label"
            }
        ]
        """
        image_path = Path(image_path)
        img = Image.open(image_path).convert("RGB")
        width, height = img.size

        results = self.model.predict(
            source=str(image_path),
            conf=self.conf_threshold,
            verbose=False
        )

        suggestions: List[Dict[str, Any]] = []

        if not results:
            return suggestions

        r = results[0]

        if r.boxes is None:
            return suggestions

        for box in r.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0].item())
            cls_idx = int(box.cls[0].item()) if box.cls is not None else 0

            # Map class index → label
            if 0 <= cls_idx < len(CLASS_NAMES):
                label = CLASS_NAMES[cls_idx]
            else:
                label = "SENSITIVE"

            color = LABEL_COLORS.get(label, "#FF0000")

            # Convert to ints and clamp
            x1 = max(0, min(int(x1), width - 1))
            y1 = max(0, min(int(y1), height - 1))
            x2 = max(0, min(int(x2), width - 1))
            y2 = max(0, min(int(y2), height - 1))

            w = x2 - x1
            h = y2 - y1

            if w <= 0 or h <= 0:
                continue

            auto_redact = conf >= self.auto_redact_threshold

            suggestions.append(
                {
                    "page": 0,  # overwritten later
                    "x": x1,
                    "y": y1,
                    "width": w,
                    "height": h,
                    "confidence": conf,
                    "label": label,
                    "color": color,
                    "auto_redact": auto_redact,
                    # simple grouping: same page + same label
                    "group_key": f"{label}",
                }
            )

        return suggestions