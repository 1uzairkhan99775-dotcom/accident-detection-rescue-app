from datetime import datetime, timezone
import hashlib
import json
import os
import threading
import uuid

try:
    from bson import ObjectId as BsonObjectId
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError
except ImportError:
    BsonObjectId = None
    MongoClient = None
    PyMongoError = Exception


_DB_LOCK = threading.Lock()
_CACHED_DB = None
_DEFAULT_MOCK_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "instance", "local_db.json"
)


def parse_object_id(value):
    """Convert an id string to bson.ObjectId when valid/available, else string."""
    if value is None:
        return None
    if BsonObjectId is not None:
        try:
            return BsonObjectId(str(value))
        except Exception:
            return str(value)
    return str(value)


def _seed_data():
    """Return initial demo user and sample accidents for local fallback mode."""
    demo_password = hashlib.sha256("Test@1234".encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    return {
        "users": [
            {
                "_id": uuid.uuid4().hex[:24],
                "username": "gurungebraj22@gmail.com",
                "password": demo_password,
            }
        ],
        "accidents": [
            {
                "_id": "65a000000000000000000001",
                "address": "Lakeside Rd, Pokhara 33700, Nepal",
                "city": "Pokhara",
                "latitude": 28.2096,
                "longitude": 83.9596,
                "severityInPercentage": 88.0,
                "severity": "High",
                "date": now.replace(month=max(1, now.month - 2) if now.month > 2 else 10).isoformat(),
                "image_url": "http://127.0.0.1:8080/static/images/1.png",
                "rescueNumber": "1122",
            },
            {
                "_id": "65a000000000000000000002",
                "address": "Prithvi Chowk, Pokhara 33700, Nepal",
                "city": "Pokhara",
                "latitude": 28.2069,
                "longitude": 83.9876,
                "severityInPercentage": 64.0,
                "severity": "Moderate",
                "date": now.replace(month=max(1, now.month - 1) if now.month > 1 else 11).isoformat(),
                "image_url": "http://127.0.0.1:8080/static/images/2.png",
                "rescueNumber": "1122",
            },
            {
                "_id": "65a000000000000000000003",
                "address": "Mahendrapul, Pokhara 33700, Nepal",
                "city": "Pokhara",
                "latitude": 28.2367583,
                "longitude": 83.9960459,
                "severityInPercentage": 92.0,
                "severity": "Extreme",
                "date": now.isoformat(),
                "image_url": "http://127.0.0.1:8080/static/images/3.png",
                "rescueNumber": "1122",
            },
        ],
    }


def _normalize_value(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if BsonObjectId is not None and isinstance(value, BsonObjectId):
        return str(value)
    if isinstance(value, dict):
        return {k: _normalize_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_normalize_value(v) for v in value]
    return value


class _InsertOneResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class LocalJsonCollection:
    """Minimal pymongo-compatible collection backed by a local JSON file."""

    def __init__(self, storage_path, name):
        self.storage_path = storage_path
        self.name = name

    def _load_all(self):
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        if not os.path.exists(self.storage_path):
            data = _seed_data()
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return data
        with open(self.storage_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if self.name not in data:
            data[self.name] = []
        return data

    def _save_all(self, data):
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @staticmethod
    def _matches(doc, query):
        if not query:
            return True
        for key, expected in query.items():
            actual = doc.get(key)
            if key == "_id":
                if str(actual) != str(expected):
                    return False
            elif actual != expected:
                return False
        return True

    def find_one(self, query=None):
        with _DB_LOCK:
            data = self._load_all()
            for doc in data.get(self.name, []):
                if self._matches(doc, query):
                    return dict(doc)
        return None

    def find(self, query=None):
        with _DB_LOCK:
            data = self._load_all()
            return [dict(doc) for doc in data.get(self.name, []) if self._matches(doc, query)]

    def insert_one(self, document):
        with _DB_LOCK:
            data = self._load_all()
            doc = _normalize_value(dict(document))
            if "_id" not in doc or not doc["_id"]:
                doc["_id"] = uuid.uuid4().hex[:24]
            data.setdefault(self.name, []).append(doc)
            self._save_all(data)
            return _InsertOneResult(doc["_id"])


class LocalJsonDatabase:
    """Minimal pymongo-compatible database backed by a local JSON file."""

    def __init__(self, storage_path=_DEFAULT_MOCK_PATH):
        self.storage_path = storage_path
        self.accidents = LocalJsonCollection(storage_path, "accidents")
        self.users = LocalJsonCollection(storage_path, "users")


def get_database():
    """Return real MongoDB database when reachable, otherwise LocalJsonDatabase."""
    global _CACHED_DB
    if _CACHED_DB is not None:
        return _CACHED_DB

    use_mock = os.getenv("USE_MOCK_DB", "").lower() in ("1", "true", "yes")
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")

    if not use_mock and MongoClient is not None:
        try:
            client = MongoClient(mongo_uri, serverSelectionTimeoutMS=1500)
            client.admin.command("ping")
            _CACHED_DB = client.flask_database
            print(f"[DB] Connected to MongoDB at {mongo_uri}")
            return _CACHED_DB
        except Exception as exc:
            print(f"[DB] MongoDB unavailable ({exc}); using local JSON fallback at {_DEFAULT_MOCK_PATH}")
    else:
        print(f"[DB] Using local JSON fallback at {_DEFAULT_MOCK_PATH}")

    _CACHED_DB = LocalJsonDatabase(_DEFAULT_MOCK_PATH)
    return _CACHED_DB
