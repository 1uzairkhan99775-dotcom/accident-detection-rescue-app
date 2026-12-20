import os
import re
from urllib.parse import quote, urlparse
import requests
from dotenv import load_dotenv

load_dotenv()


def _is_configured(value):
    return bool(
        value
        and value.strip()
        and not value.strip().startswith("local-dev")
        and not value.strip().startswith("(!Note")
    )


def _is_public_url(url):
    if not url:
        return False
    parsed = urlparse(str(url).strip())
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    return host not in ("", "localhost", "127.0.0.1", "0.0.0.0")


def sanitize_whatsapp_digits(number):
    """Strip non-digits and normalize local 03xx Pakistani mobile numbers to 923xx."""
    if not number:
        return ""
    cleaned = str(number).strip()
    if cleaned.startswith("whatsapp:"):
        cleaned = cleaned[len("whatsapp:") :]
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) == 11 and digits.startswith("03"):
        digits = "92" + digits[1:]
    return digits


def build_accident_alert_message(
    latitude,
    longitude,
    severity,
    location,
    rescue_number="1122",
    image_url=None,
    date_str=None,
    city=None,
    accident_id=None,
):
    """Build formatted emergency alert message with full dashboard accident details."""
    maps_link = f"https://www.google.com/maps/search/?api=1&query={latitude},{longitude}"
    lines = [
        f"🚨 *Accident Alert* - Severity: {severity}",
        f"📅 Date & Time: {date_str or 'Just now'}",
        f"📍 Location: {location}",
    ]
    if city:
        lines.append(f"🏙️ City: {city}")
    lines.extend(
        [
            f"🌐 Coordinates: {latitude}, {longitude}",
            f"🗺️ Google Map: {maps_link}",
            f"🚑 Rescue Helpline: {rescue_number} (Rescue 1122) | Police: 15 | Fire: 16",
        ]
    )
    if image_url:
        lines.append(f"📸 Accident Picture: {image_url}")
    if accident_id:
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")
        lines.append(f"🔗 Dashboard: {frontend_url}/dashboard/accident/{accident_id}")
    return "\n".join(lines)


def build_wa_me_link(phone, message):
    """Build a click-to-chat wa.me URL pre-filled with the alert message."""
    digits = sanitize_whatsapp_digits(phone)
    encoded = quote(message)
    if digits:
        return f"https://wa.me/{digits}?text={encoded}"
    return f"https://wa.me/?text={encoded}"


def _upload_meta_media(phone_id, cloud_token, frame_bytes):
    """Upload raw JPEG bytes directly to Meta WhatsApp Cloud API and return media ID."""
    resp = requests.post(
        f"https://graph.facebook.com/v19.0/{phone_id}/media",
        headers={"Authorization": f"Bearer {cloud_token}"},
        data={"messaging_product": "whatsapp"},
        files={"file": ("accident.jpg", frame_bytes, "image/jpeg")},
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json().get("id")


def send_whatsapp_alert(
    latitude,
    longitude,
    severity,
    location,
    phone=None,
    rescue_number=None,
    image_url=None,
    frame_bytes=None,
    date_str=None,
    city=None,
    accident_id=None,
):
    """
    Send WhatsApp accident alert (with image when public URL is available) via
    Twilio, Meta Cloud API, or CallMeBot when configured; otherwise return wa.me link.
    """
    rescue_num = (rescue_number or os.getenv("RESCUE_NUMBER") or "1122").strip()
    target_phone = (phone or os.getenv("WHATSAPP_TO") or "").strip()
    message = build_accident_alert_message(
        latitude=latitude,
        longitude=longitude,
        severity=severity,
        location=location,
        rescue_number=rescue_num,
        image_url=image_url,
        date_str=date_str,
        city=city,
        accident_id=accident_id,
    )
    wa_link = build_wa_me_link(target_phone, message)

    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID")
    twilio_token = os.getenv("TWILIO_AUTH_TOKEN")
    twilio_from = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

    digits = sanitize_whatsapp_digits(target_phone)

    if (
        _is_configured(twilio_sid)
        and _is_configured(twilio_token)
        and digits
    ):
        to_val = f"whatsapp:+{digits}"
        from_val = twilio_from if twilio_from.startswith("whatsapp:") else f"whatsapp:{twilio_from}"
        twilio_data = {"From": from_val, "To": to_val, "Body": message}
        if _is_public_url(image_url):
            twilio_data["MediaUrl"] = image_url
        resp = requests.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{twilio_sid.strip()}/Messages.json",
            auth=(twilio_sid.strip(), twilio_token.strip()),
            data=twilio_data,
            timeout=15,
        )
        if not resp.ok:
            raise RuntimeError(f"Twilio error {resp.status_code}: {resp.text}")
        payload = resp.json()
        return {
            "status": "sent",
            "provider": "twilio",
            "sid": payload.get("sid"),
            "to": f"+{digits}",
            "rescue_number": rescue_num,
            "image_url": image_url or "",
            "media_attached": _is_public_url(image_url),
            "wa_link": wa_link,
            "message": "WhatsApp alert sent via Twilio.",
        }

    cloud_token = os.getenv("WHATSAPP_CLOUD_TOKEN")
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

    if _is_configured(cloud_token) and _is_configured(phone_id) and digits:
        media_id = None
        if frame_bytes:
            try:
                media_id = _upload_meta_media(phone_id, cloud_token, frame_bytes)
            except Exception as exc:
                print(f"Meta media upload warning: {exc}")

        if media_id:
            cloud_payload = {
                "messaging_product": "whatsapp",
                "to": digits,
                "type": "image",
                "image": {"id": media_id, "caption": message},
            }
        elif _is_public_url(image_url):
            cloud_payload = {
                "messaging_product": "whatsapp",
                "to": digits,
                "type": "image",
                "image": {"link": image_url, "caption": message},
            }
        else:
            cloud_payload = {
                "messaging_product": "whatsapp",
                "to": digits,
                "type": "text",
                "text": {"body": message},
            }
        resp = requests.post(
            f"https://graph.facebook.com/v19.0/{phone_id}/messages",
            headers={
                "Authorization": f"Bearer {cloud_token}",
                "Content-Type": "application/json",
            },
            json=cloud_payload,
            timeout=15,
        )
        resp.raise_for_status()
        return {
            "status": "sent",
            "provider": "meta_cloud",
            "to": target_phone,
            "rescue_number": rescue_num,
            "image_url": image_url or "",
            "wa_link": wa_link,
            "message": "WhatsApp alert sent via WhatsApp Cloud API.",
        }

    callmebot_key = os.getenv("CALLMEBOT_API_KEY")
    if _is_configured(callmebot_key) and digits:
        resp = requests.get(
            "https://api.callmebot.com/whatsapp.php",
            params={
                "phone": digits,
                "text": message,
                "apikey": callmebot_key.strip(),
            },
            timeout=15,
        )
        resp.raise_for_status()
        return {
            "status": "sent",
            "provider": "callmebot",
            "to": target_phone,
            "rescue_number": rescue_num,
            "image_url": image_url or "",
            "wa_link": wa_link,
            "message": "WhatsApp alert sent via CallMeBot.",
        }

    print(f"[DEV WHATSAPP] To={target_phone or 'wa.me-manual'} | Rescue={rescue_num} | {message}")
    return {
        "status": "mocked",
        "provider": "wa_me",
        "to": target_phone,
        "rescue_number": rescue_num,
        "image_url": image_url or "",
        "wa_link": wa_link,
        "alert_text": message,
        "message": "WhatsApp alert prepared (open wa_link or add CALLMEBOT_API_KEY / Twilio / Meta Cloud credentials in server/.env for automatic sending).",
    }
