from flask import Blueprint, jsonify, request, current_app
from db import get_database, parse_object_id
from services.accident_recorder import record_accident_event
import base64
import os
from dotenv import load_dotenv
load_dotenv()

# Blueprint and the mongo db collection setup...
accident_bp = Blueprint('accident', __name__, url_prefix='/api/v1/accident')
mongo_db = get_database()
accidents_collection = mongo_db.accidents
users_collection = mongo_db.users


def _serialize_accident(data):
    return {
        "id": str(data['_id']),
        "address": data['address'],
        "city": data['city'],
        "latitude": data['latitude'],
        "longitude": data['longitude'],
        "severityInPercentage": data['severityInPercentage'],
        "severity": data['severity'],
        "date": data['date'],
        "image_url": data['image_url'],
        "rescueNumber": data.get('rescueNumber', os.getenv('RESCUE_NUMBER', '1122')),
        "whatsappLink": data.get('whatsappLink', ''),
    }


# Create route
@accident_bp.route('/create', methods=['POST'])
def create_accident():
    if request.method == 'POST':
        accident_data = request.get_json() or {}

        frame_base64 = accident_data.get('frame', '')
        frame_bytes = base64.b64decode(frame_base64) if frame_base64 else b''

        try:
            recorded = record_accident_event(
                frame_bytes=frame_bytes,
                static_folder=current_app.static_folder,
                host_url=request.host_url,
                address=accident_data['address'],
                city=accident_data['city'],
                latitude=accident_data['latitude'],
                longitude=accident_data['longitude'],
                severity_pct=accident_data['severityInPercentage'],
                severity=accident_data['severity'],
                rescue_number=accident_data.get('rescueNumber'),
                whatsapp_phone=accident_data.get('whatsappPhone'),
            )
        except Exception as e:
            print(f'Error saving accident: {str(e)}')
            return jsonify({
                "status": 'error',
                "message": f"Failed to save accident: {str(e)}"
            }), 500

        return jsonify({
            "status": "success",
            "message": "Accident data saved successfully.",
            "accident_id": recorded["accident_id"],
            "image_url": recorded["image_url"],
            "rescueNumber": recorded["rescueNumber"],
            "whatsapp": recorded["whatsapp"],
        }), 201
    else:
        return jsonify({
            "status": 'Something went wrong.'
        }), 404

# List Route
@accident_bp.route('/all', methods=['GET'])
def get_all_accidents():
    allDatas = accidents_collection.find()
    return jsonify({
        "status": "success",
        "datas": [_serialize_accident(data) for data in allDatas]
    })


# Individual Accident Route
@accident_bp.route('/<accidentId>', methods=['GET'])
def get_single_accident(accidentId):
    accident_id = parse_object_id(accidentId)
    accident = accidents_collection.find_one({"_id": accident_id})
    if accident:
        return jsonify({
            "status": "success",
            "data": _serialize_accident(accident)
        })
    else:
        return jsonify({
            "status": "error",
            "message": "Accident not found"
        }), 404
