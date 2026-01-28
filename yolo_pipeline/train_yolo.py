from ultralytics import YOLO
from pathlib import Path

DATA_YAML = r"C:\projects\redactor\yolo_pipeline\data.yaml"
MODEL_OUT = r"C:\projects\redactor\yolo_models"


def main():
    Path(MODEL_OUT).mkdir(parents=True, exist_ok=True)

    model = YOLO("yolov8n.pt")  # small, fast starter

    model.train(
        data=DATA_YAML,
        epochs=50,
        imgsz=1024,
        project=MODEL_OUT,
        name="sensitive_yolo",
        batch=8,
    )


if __name__ == "__main__":
    main()
