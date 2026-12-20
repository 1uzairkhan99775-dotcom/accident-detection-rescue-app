from flask import Blueprint, current_app, jsonify, request
from flask_mail import Message
import os
from dotenv import load_dotenv
from services.whatsapp import send_whatsapp_alert
load_dotenv()

emails = Blueprint('emails', __name__, url_prefix='/api/v1/emails')


def _has_real_smtp_config():
    vals = [os.getenv('EMAIL'), os.getenv('PASSWORD'), os.getenv('SENDTO')]
    return all(v and v.strip() and not v.strip().startswith('local-dev') for v in vals)


@emails.route('/send-email', methods=['POST'])
def send_email():
    payload = request.get_json() or {}
    latitude = payload.get('latitude')
    longitude = payload.get('longitude')
    severity = payload.get('severity')
    location = payload.get('location')
    rescue_number = payload.get('rescue_number') or os.getenv('RESCUE_NUMBER', '1122')
    googleMapLink = 'https://www.google.com/maps/search/?api=1&query={},{}'.format(latitude, longitude)
    body = "🚨 Accident Alert - Severity({})\nLocation:{}\nGoogle Map: {}\nRescue Helpline: {}".format(
        severity, location, googleMapLink, rescue_number
    )

    if not _has_real_smtp_config():
        print(f"[DEV EMAIL] To={os.getenv('SENDTO', 'local-dev-recipient@example.com')} | {body}")
        return jsonify({
            "status": "mocked",
            "message": "Email logged (local dev mode - SMTP credentials not configured)."
        })

    msg = Message(
        subject="🚨 Accident Alert - Severity({})".format(severity),
        sender=os.getenv('EMAIL'),
        recipients=[os.getenv('SENDTO')]
    )
    msg.body = body
    current_app.extensions['mail'].send(msg)
    return jsonify({
        "message": "Email sent successfully."
    })


@emails.route('/send-whatsapp', methods=['POST'])
def send_whatsapp():
    payload = request.get_json() or {}
    latitude = payload.get('latitude')
    longitude = payload.get('longitude')
    severity = payload.get('severity', 'Unknown')
    location = payload.get('location', 'Unknown location')
    phone = payload.get('phone')
    rescue_number = payload.get('rescue_number') or os.getenv('RESCUE_NUMBER', '1122')
    image_url = payload.get('image_url')
    date_str = payload.get('date')
    city = payload.get('city')
    accident_id = payload.get('accident_id')

    try:
        result = send_whatsapp_alert(
            latitude=latitude,
            longitude=longitude,
            severity=severity,
            location=location,
            phone=phone,
            rescue_number=rescue_number,
            image_url=image_url,
            date_str=date_str,
            city=city,
            accident_id=accident_id,
        )
        return jsonify(result), 200
    except Exception as exc:
        print(f"Error sending WhatsApp alert: {exc}")
        return jsonify({
            "status": "error",
            "message": f"Failed to send WhatsApp alert: {str(exc)}"
        }), 500