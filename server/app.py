from flask import request, Response, Flask, jsonify, session, send_from_directory
from flask_mail import Mail, Message
from flask_cors import CORS, cross_origin
from blueprints.auth.auth import auth_bp
from blueprints.accident.accident import accident_bp
from blueprints.public.public import public_bp
from blueprints.emails.emails import emails

# AUTH AND MONGODB
from db import get_database
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
import datetime

# CLOUDINARY
import cloudinary
import cloudinary.api
import os
from dotenv import load_dotenv
load_dotenv()

mongo_db = get_database()

app = Flask(__name__, static_folder='static')
app.config['UPLOAD_FOLDER'] = 'static/videos'

# JWT... 
jwt = JWTManager(app)
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY') or 'local-dev-jwt-secret-key-with-at-least-32-bytes'
app.config['JWT_ACCESS_TOKEN_EXPIRES']=datetime.timedelta(days=1)

# MAIL...
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USERNAME'] = os.getenv('EMAIL')
app.config['MAIL_PASSWORD'] = os.getenv('PASSWORD')
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = True
mail = Mail(app)

# ALL BLUEPRINTS...
app.register_blueprint(auth_bp)
app.register_blueprint(accident_bp)
app.register_blueprint(public_bp)
app.register_blueprint(emails)

import re

accidents_collection = mongo_db.accidents
users_collection = mongo_db.users

allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    re.compile(r"^https://.*\.vercel\.app$"),
    re.compile(r"^https://.*\.hf\.space$"),
    re.compile(r"^https://.*\.trycloudflare\.com$"),
]
if os.getenv("FRONTEND_URL"):
    allowed_origins.append(os.getenv("FRONTEND_URL").rstrip("/"))

CORS(app, origins=allowed_origins, supports_credentials=True)

if __name__ == '__main__':
    port = int(os.getenv("PORT", 8080))
    app.run(debug=False, host="0.0.0.0", port=port)