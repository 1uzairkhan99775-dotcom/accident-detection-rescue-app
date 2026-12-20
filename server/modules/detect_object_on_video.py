import math
import os
import cv2
import cvzone
from ultralytics import YOLO

_ACCIDENT_MODEL = None


def _get_accident_model():
    global _ACCIDENT_MODEL
    if _ACCIDENT_MODEL is None:
        model_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "models",
            "i1-yolov8s.pt",
        )
        _ACCIDENT_MODEL = YOLO(model_path)
    return _ACCIDENT_MODEL


def detect_object_on_video(video_path, conf_threshold=0.4, on_frame_result=None):
    """Stream annotated frames from the accident-detection YOLOv8 model."""
    cap = cv2.VideoCapture(video_path)
    model = _get_accident_model()

    try:
        while True:
            success, img = cap.read()
            if not success or img is None:
                break

            results = model(img, stream=True, verbose=False)
            frame_max_conf = 0.0
            for r in results:
                for box in r.boxes:
                    conf = math.ceil((box.conf[0] * 100)) / 100
                    if conf < conf_threshold:
                        continue
                    x1, y1, x2, y2 = [int(v) for v in box.xyxy[0]]
                    w, h = x2 - x1, y2 - y1
                    cls_id = int(box.cls[0])
                    label = str(model.names.get(cls_id, "Accident")).upper()
                    cvzone.cornerRect(img, (x1, y1, w, h))
                    cvzone.putTextRect(
                        img,
                        f"{label} {conf}",
                        (max(0, x1), max(35, y1)),
                        colorR=(0, 165, 255),
                    )
                    if conf > frame_max_conf:
                        frame_max_conf = conf

            if on_frame_result is not None:
                on_frame_result(img, frame_max_conf)

            yield img
    finally:
        cap.release()
