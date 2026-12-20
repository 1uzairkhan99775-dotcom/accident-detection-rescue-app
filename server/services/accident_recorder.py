from datetime import datetime
import os
import uuid
import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv
from db import get_database
from services.whatsapp import send_whatsapp_alert

load_dotenv()


def _has_real_cloudinary_config():
    vals = [os.getenv("CLOUD_NAME"), os.getenv("API_KEY"), os.getenv("API_SECRET")]
    return all(v and v.strip() and not v.strip().startswith("local-dev") for v in vals)


def save_accident_frame(frame_bytes, static_folder, host_url="http://127.0.0.1:8080"):
    """Upload accident frame to Cloudinary when configured, else save locally under static/uploads."""
    if _has_real_cloudinary_config():
        cloudinary.config(
            cloud_name=os.getenv("CLOUD_NAME"),
            api_key=os.getenv("API_KEY"),
            api_secret=os.getenv("API_SECRET"),
        )
        cloudinary_response = cloudinary.uploader.upload(frame_bytes, folder="accident_frames")
        return cloudinary_response.get("secure_url") or cloudinary_response["url"]

    uploads_dir = os.path.join(static_folder, "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    with open(os.path.join(uploads_dir, filename), "wb") as f:
        f.write(frame_bytes)
    return f"{host_url.rstrip('/')}/static/uploads/{filename}"


def record_accident_event(
    *,
    frame_bytes,
    static_folder,
    host_url="http://127.0.0.1:8080",
    address="Mahendrapul, Pokhara 33700, Nepal",
    city="Pokhara",
    latitude=28.2367583,
    longitude=83.9960459,
    severity_pct=0.0,
    severity="Moderate",
    rescue_number=None,
    whatsapp_phone=None,
):
    """Persist an accident record with image and trigger WhatsApp alert."""
    image_url = save_accident_frame(frame_bytes, static_folder, host_url=host_url)
    rescue_num = str(rescue_number or os.getenv("RESCUE_NUMBER", "1122"))
    event_time = datetime.now()
    date_display = event_time.strftime("%Y-%m-%d %I:%M:%S %p")
    accident_id = uuid.uuid4().hex[:24]

    try:
        whatsapp_result = send_whatsapp_alert(
            latitude=latitude,
            longitude=longitude,
            severity=f"{severity} ({severity_pct}%)",
            location=address,
            phone=whatsapp_phone,
            rescue_number=rescue_num,
            image_url=image_url,
            frame_bytes=frame_bytes,
            date_str=date_display,
            city=city,
            accident_id=accident_id,
        )
    except Exception as exc:
        print(f"Auto WhatsApp alert warning: {exc}")
        whatsapp_result = {"status": "error", "message": str(exc), "wa_link": ""}

    mongo_db = get_database()
    doc = {
        "address": address,
        "city": city,
        "latitude": latitude,
        "longitude": longitude,
        "severityInPercentage": severity_pct,
        "severity": severity,
        "date": event_time,
        "image_url": image_url,
        "rescueNumber": rescue_num,
        "whatsappLink": (whatsapp_result or {}).get("wa_link", ""),
    }
    if os.getenv("MONGO_URI"):
        result = mongo_db.accidents.insert_one(doc)
        final_id = str(result.inserted_id)
    else:
        doc["_id"] = accident_id
        result = mongo_db.accidents.insert_one(doc)
        final_id = str(result.inserted_id)

    return {
        "accident_id": final_id,
        "image_url": image_url,
        "rescueNumber": rescue_num,
        "whatsapp": whatsapp_result,
    }
