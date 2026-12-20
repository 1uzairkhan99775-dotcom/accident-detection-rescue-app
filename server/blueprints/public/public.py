import json
import os
import threading
from flask import Blueprint, Response, jsonify, request, current_app
from PIL import Image
from ultralytics import YOLO
from werkzeug.utils import secure_filename
import cv2
from modules.detect_object_on_video import detect_object_on_video
from services.accident_recorder import record_accident_event

# PUBLIC BLUEPRINT...
public_bp = Blueprint('public', __name__, url_prefix='/api/v1/public')

_VIDEO_STATUS_LOCK = threading.Lock()
_VIDEO_DETECTION_STATUS = {}


def _set_video_status(video_name, updates):
    with _VIDEO_STATUS_LOCK:
        entry = _VIDEO_DETECTION_STATUS.setdefault(
            video_name,
            {
                "path": video_name,
                "status": "queued",
                "frames_processed": 0,
                "accident_detected": False,
                "max_confidence": 0.0,
                "accident_id": "",
                "image_url": "",
                "address": "Mahendrapul, Pokhara 33700, Nepal",
                "latitude": 28.2367583,
                "longitude": 83.9960459,
                "rescue_number": os.getenv("RESCUE_NUMBER", "1122"),
                "whatsapp_status": "",
                "whatsapp_provider": "",
                "whatsapp_link": "",
            },
        )
        entry.update(updates)
        return dict(entry)


def _get_video_status(video_name):
    with _VIDEO_STATUS_LOCK:
        return dict(_VIDEO_DETECTION_STATUS.get(video_name, {"path": video_name, "status": "unknown"}))


# DETECT OBJECT ON IMAGE
def detect_object_on_image(image_file):
    model = YOLO('./models/i1-yolov8s.pt')
    results = model.predict(image_file)
    result = results[0]
    output = []
    for box in result.boxes:
        x1, y1, x2, y2 = [round(x) for x in box.xyxy[0].tolist()]
        class_id = box.cls[0].item()
        prob = round(box.conf[0].item(), 2)
        output.append([x1, y1, x2, y2, result.names[class_id], prob])
    return output


# GENERATE FRAMES
def generate_frames(
    path_x='',
    video_name='',
    static_folder='static',
    host_url='http://127.0.0.1:8080',
    latitude=28.2367583,
    longitude=83.9960459,
    address='Mahendrapul, Pokhara 33700, Nepal',
    city='Pokhara',
):
    triggered = False
    frames_count = 0
    best_conf = 0.0

    if video_name:
        _set_video_status(
            video_name,
            {
                "status": "processing",
                "frames_processed": 0,
                "accident_detected": False,
                "max_confidence": 0.0,
                "accident_id": "",
                "image_url": "",
                "address": address,
                "latitude": latitude,
                "longitude": longitude,
                "whatsapp_status": "",
                "whatsapp_provider": "",
                "whatsapp_link": "",
            },
        )

    def handle_frame(frame, frame_max_conf):
        nonlocal triggered, frames_count, best_conf
        frames_count += 1
        if frame_max_conf > best_conf:
            best_conf = frame_max_conf

        if video_name and frame_max_conf >= 0.4 and not triggered:
            triggered = True
            ok, encoded = cv2.imencode('.jpg', frame)
            frame_bytes = encoded.tobytes() if ok else b''
            severity_pct = round(frame_max_conf * 100, 1)
            severity_label = "High" if severity_pct >= 70 else "Moderate"
            recorded = record_accident_event(
                frame_bytes=frame_bytes,
                static_folder=static_folder,
                host_url=host_url,
                address=address,
                city=city,
                latitude=latitude,
                longitude=longitude,
                severity_pct=severity_pct,
                severity=severity_label,
            )
            wa = recorded.get("whatsapp") or {}
            _set_video_status(
                video_name,
                {
                    "frames_processed": frames_count,
                    "accident_detected": True,
                    "max_confidence": best_conf,
                    "accident_id": recorded.get("accident_id", ""),
                    "image_url": recorded.get("image_url", ""),
                    "address": address,
                    "latitude": latitude,
                    "longitude": longitude,
                    "rescue_number": recorded.get("rescueNumber", "1122"),
                    "whatsapp_status": wa.get("status", ""),
                    "whatsapp_provider": wa.get("provider", ""),
                    "whatsapp_link": wa.get("wa_link", ""),
                },
            )
        elif video_name and frames_count % 5 == 0:
            _set_video_status(
                video_name,
                {
                    "frames_processed": frames_count,
                    "max_confidence": best_conf,
                },
            )

    yolo_output = detect_object_on_video(path_x, on_frame_result=handle_frame)
    for detection_ in yolo_output:
        _, buffer = cv2.imencode('.jpg', detection_)
        frame = buffer.tobytes()
        yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

    if video_name:
        _set_video_status(
            video_name,
            {
                "status": "completed",
                "frames_processed": frames_count,
                "max_confidence": best_conf,
            },
        )


# ROUTES FOR HOME...
@public_bp.route('/', methods=['GET'])
def return_home():
    return jsonify({"message": "Welcome to home api page."})


# ROUTES FOR APPLY MODEL...
@public_bp.route('/apply-model', methods=['POST'])
def detect_object():
    try:
        image_file = request.files['image']
        boxes = detect_object_on_image(Image.open(image_file.stream))
        return Response(json.dumps(boxes), mimetype='application/json')
    except Exception as e:
        return jsonify({"status": 'error', 'message': str(e)})


# ROUTES FOR UPLOAD VIDEO...
@public_bp.route('/upload-video', methods=['POST'])
def api_video():
    video_file = request.files['image']
    os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
    video_path = secure_filename(video_file.filename)
    video_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], video_path))
    _set_video_status(video_path, {"status": "uploaded", "accident_detected": False, "max_confidence": 0.0})
    return Response(
        json.dumps({"status": "success", "path": video_path}),
        mimetype='application/json',
    )


# ROUTES FOR VIDEO DETECTION STATUS...
@public_bp.route('/video-status/<path>', methods=['GET'])
def video_status(path):
    safe_path = secure_filename(path)
    return jsonify(_get_video_status(safe_path))


# ROUTES FOR SHOW VIDEO...
@public_bp.route('/show-video/static/videos/<path>', methods=['GET'])
def show_video(path):
    safe_path = secure_filename(path)
    final_path = os.path.join(current_app.config['UPLOAD_FOLDER'], safe_path)
    static_folder = current_app.static_folder
    host_url = request.host_url

    try:
        latitude = float(request.args.get('lat', 28.2367583))
        longitude = float(request.args.get('lng', 83.9960459))
    except (TypeError, ValueError):
        latitude = 28.2367583
        longitude = 83.9960459
    address = (request.args.get('address') or f"Lat {latitude}, Lng {longitude}").strip()
    if not request.args.get('address') and 'lat' not in request.args:
        address = "Mahendrapul, Pokhara 33700, Nepal"
    city = (request.args.get('city') or "Current Location" if 'lat' in request.args else "Pokhara").strip()

    return Response(
        generate_frames(
            path_x=final_path,
            video_name=safe_path,
            static_folder=static_folder,
            host_url=host_url,
            latitude=latitude,
            longitude=longitude,
            address=address,
            city=city,
        ),
        mimetype='multipart/x-mixed-replace; boundary=frame',
    )


# ROUTES FOR WEBCAM...
@public_bp.route('/webcam', methods=['GET'])
def api_webcam():
    return Response(generate_frames(path_x=0), mimetype='multipart/x-mixed-replace; boundary=frame')