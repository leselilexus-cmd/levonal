import os
import uuid
import magic
import bleach
import random
import hashlib
import logging
# import pyclamd
import json
import secrets
import PyPDF2
import re
from PIL import Image
from waitress import serve
from flask_wtf.csrf import CSRFProtect
from flask_talisman import Talisman
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, jsonify, send_file, render_template, g
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from logging.handlers import RotatingFileHandler
from flask_migrate import Migrate
from flask_mail import Mail, Message

# Import models
from models import db, User, App, Download, ActiveUser, Donation, Subscriber

# Load environment variables
load_dotenv()

# ==================== CONFIGURATION ====================
app = Flask(__name__)

# Rate Limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    storage_uri="memory://"
)

# CSRF Protection
csrf = CSRFProtect(app)

# Security Headers
@app.before_request
def generate_nonce():
    g.nonce = secrets.token_urlsafe(16)

Talisman(app,
         force_https=True,
         session_cookie_secure=True,
         session_cookie_http_only=True,
         session_cookie_samesite='Strict',
         content_security_policy={
             'default-src': "'self'",
             'script-src': ["'self'", "https://cdnjs.cloudflare.com", "'nonce-{g.nonce}'"],
             'style-src': ["'self'", "https://fonts.googleapis.com"],
             'font-src': ["'self'", "https://fonts.gstatic.com"],
         })

# Proxy Fix
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

# CORS
CORS(app, supports_credentials=True)

# Login Manager
login_manager = LoginManager(app)
login_manager.login_view = "login"

# App Configuration
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY", "CHANGE_ME_NOW")
import os
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///' + os.path.join(basedir, 'levonal.db'))
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB

# Email Configuration
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.yahoo.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.environ.get('MAIL_USE_TLS', 'True').lower() == 'true'
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USER')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASS')

# Initialize extensions
db.init_app(app)
migrate = Migrate(app, db)
mail = Mail(app)

# Create upload folder
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'proofs'), exist_ok=True)

# Create database tables
with app.app_context():
    db.create_all()

# ==================== CONSTANTS ====================
ALLOWED_PROOF_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
ALLOWED_EXTENSIONS = {'apk', 'exe', 'zip', 'msi', 'deb'}
ALLOWED_MIME_TYPES = {
    'application/vnd.android.package-archive',
    'application/x-msdownload',
    'application/zip',
    'application/x-deb',
    'application/octet-stream'
}

# ==================== HELPER FUNCTIONS ====================
def allowed_proof_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_PROOF_EXTENSIONS

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def validate_proof_file(file_path):
    """Basic validation of proof file. Returns (is_valid, reason)"""
    mime = magic.from_file(file_path, mime=True)
    if mime.startswith('image/'):
        try:
            img = Image.open(file_path)
            img.verify()
            return True, "Image is valid"
        except Exception as e:
            return False, f"Corrupt image: {e}"
    elif mime == 'application/pdf':
        try:
            with open(file_path, 'rb') as f:
                PyPDF2.PdfReader(f)
            return True, "PDF is valid"
        except Exception as e:
            return False, f"Corrupt PDF: {e}"
    else:
        return False, "File must be an image or PDF"

def is_password_strong(password):
    """Validate password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number"
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"
    return True, "Password is strong"

def clamav_scan(file_path):
    """Scan a file with ClamAV - DISABLED"""
    return None  # Always return None (scan unavailable)

def log_security_event(event_type, user_id=None, details=None):
    log_data = {
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type,
        'user_id': user_id,
        'ip': request.remote_addr,
        'user_agent': request.user_agent.string if request.user_agent else 'Unknown',
        'details': details
    }
    app.logger.warning(f"SECURITY: {json.dumps(log_data)}")

def hash_file(path):
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            sha.update(chunk)
    return sha.hexdigest()

def update_active_user(user):
    active = ActiveUser.query.get(user.id)
    if active:
        active.last_seen = datetime.utcnow()
    else:
        db.session.add(ActiveUser(user_id=user.id, user_type=user.user_type))
    db.session.commit()

# ==================== LOGIN MANAGER ====================
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or current_user.user_type != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return wrapper

# ==================== PUBLIC ROUTES ====================
@app.route('/api/donate', methods=['POST'])
@limiter.limit("5 per day")
def donate():
    name = request.form.get('name', '').strip()
    amount = request.form.get('amount')
    proof = request.files.get('proof')

    if not amount or not proof:
        return jsonify({'error': 'Amount and proof are required.'}), 400

    if proof.filename == '':
        return jsonify({'error': 'No file selected.'}), 400

    try:
        amount = float(amount)
    except ValueError:
        return jsonify({'error': 'Invalid amount.'}), 400

    if not allowed_proof_file(proof.filename):
        return jsonify({'error': 'Proof must be a PDF or image (png, jpg, jpeg).'}), 400

    # Save proof file
    filename = secure_filename(proof.filename)
    unique_name = f"donation_{uuid.uuid4()}_{filename}"
    proof_path = os.path.join(app.config['UPLOAD_FOLDER'], 'proofs', unique_name)
    proof.save(proof_path)

    # Validate proof file
    valid, message = validate_proof_file(proof_path)
    if not valid:
        os.remove(proof_path)
        return jsonify({'error': f'Invalid proof file: {message}'}), 400

    # Create donation record
    donation = Donation(
        user_id=current_user.id if current_user.is_authenticated else None,
        amount=amount,
        currency='ZAR',
        proof_file=proof_path,
        status='pending'
    )
    db.session.add(donation)
    db.session.commit()

    return jsonify({'message': 'Donation recorded successfully'}), 201

@app.route('/api/subscribe', methods=['POST'])
@limiter.limit("10 per day")
def subscribe():
    data = request.get_json()
    email = data.get('email', '').strip()
    if not email or '@' not in email:
        return jsonify({'error': 'Valid email required.'}), 400

    # Check if already subscribed
    existing = Subscriber.query.filter_by(email=email).first()
    if existing:
        return jsonify({'error': 'Email already subscribed.'}), 400

    # Generate token
    token = secrets.token_urlsafe(32)
    sub = Subscriber(
        email=email,
        user_id=current_user.id if current_user.is_authenticated else None,
        unsubscribe_token=token
    )
    db.session.add(sub)
    db.session.commit()

    return jsonify({'message': 'Subscription recorded'}), 201

@app.route("/api/apps/latest")
def latest_apps():
    apps = App.query.filter_by(status="approved")\
        .order_by(App.uploaded_at.desc())\
        .limit(20).all()

    return jsonify([{
        "id": a.id,
        "name": a.name,
        "description": a.description,
        "category": a.category,
        "downloads": a.downloads
    } for a in apps])

@app.route("/api/apps/most_downloaded")
def most_downloaded():
    apps = App.query.filter_by(status="approved")\
        .order_by(App.downloads.desc())\
        .limit(20).all()

    return jsonify([{
        "id": a.id,
        "name": a.name,
        "downloads": a.downloads
    } for a in apps])

@app.route("/api/app/<int:app_id>/download", methods=["POST"])
def download_app(app_id):
    app_item = App.query.get_or_404(app_id)

    if app_item.status != "approved":
        return jsonify({"error": "App not available"}), 404

    if not os.path.exists(app_item.file_path):
        return jsonify({"error": "File missing"}), 404

    app_item.downloads += 1
    db.session.add(Download(
        app_id=app_id,
        user_id=current_user.id if current_user.is_authenticated else None
    ))
    db.session.commit()

    return send_file(app_item.file_path, as_attachment=True)

# ==================== AUTH ROUTES ====================
@app.route('/api/register', methods=['POST'])
@limiter.limit("3 per hour")
def register():
    data = request.get_json()

    # Validate required fields
    if not data or not data.get('username') or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Username, email and password required"}), 400

    # Check if username exists
    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"error": "Username taken"}), 400

    # Check if email exists
    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "Email exists"}), 400

    # Password strength validation
    password = data["password"]
    is_strong, message = is_password_strong(password)
    if not is_strong:
        return jsonify({"error": message}), 400

    # Force safe user type
    user_type = data.get("user_type", "downloader")
    if user_type not in ['downloader', 'developer']:
        user_type = "downloader"

    # Create user
    user = User(
        username=data["username"],
        email=data["email"],
        password_hash=generate_password_hash(password),
        user_type=user_type,
        failed_attempts=0,
        locked_until=None
    )

    try:
        db.session.add(user)
        db.session.commit()
        return jsonify({"message": "User created successfully"}), 201
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Registration error: {e}")
        return jsonify({"error": "Registration failed"}), 500

@app.route("/api/login", methods=["POST"])
@limiter.limit("10 per minute")
def login():
    data = request.get_json()

    # Validate input
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({"error": "Username and password required"}), 400

    # Find user by username or email
    user = User.query.filter(
        (User.username == data["username"]) | (User.email == data["username"])
    ).first()

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    # Check if account is locked
    if user.locked_until and user.locked_until > datetime.utcnow():
        remaining_minutes = (user.locked_until - datetime.utcnow()).seconds // 60
        return jsonify({
            "error": f"Account is locked. Try again in {remaining_minutes} minutes."
        }), 403

    # Verify password
    if not check_password_hash(user.password_hash, data["password"]):
        user.failed_attempts += 1

        if user.failed_attempts >= 5:
            user.locked_until = datetime.utcnow() + timedelta(minutes=15)

        db.session.commit()
        return jsonify({"error": "Invalid credentials"}), 401

    # Success
    user.failed_attempts = 0
    user.locked_until = None
    user.last_login = datetime.utcnow()
    db.session.commit()

    login_user(user, remember=data.get('remember', False))

    return jsonify({
        "message": "Logged in successfully",
        "user": {
            "id": user.id,
            "username": user.username,
            "type": user.user_type
        }
    }), 200

@app.route('/api/logout', methods=['POST'])
@login_required
@limiter.limit("5 per minute")
def logout():
    ActiveUser.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    logout_user()
    return jsonify({"message": "Logged out"})

@app.route("/api/me")
@login_required
def me():
    return jsonify({
        "id": current_user.id,
        "username": current_user.username,
        "type": current_user.user_type
    })

# ==================== DEVELOPER ROUTES ====================
@app.route('/api/developer/upload', methods=['POST'])
@login_required
@limiter.limit("10 per hour")
def upload_app():
    if current_user.user_type not in ['developer', 'admin']:
        return jsonify({'error': 'Not authorized'}), 403

    # Get form fields
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    category = request.form.get('category', '').strip()
    file = request.files.get('file')
    agree = request.form.get('agree')

    # Validate required fields
    if not name or not description or not file or not agree:
        return jsonify({'error': 'Missing fields'}), 400

    # Sanitize description
    description = bleach.clean(description, tags=[], strip=True)

    # Validate file extension
    if not allowed_file(file.filename):
        return jsonify({'error': 'File type not allowed'}), 400

    # Validate MIME type
    mime = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)
    if mime not in ALLOWED_MIME_TYPES:
        return jsonify({'error': 'Invalid file content'}), 400

    # Save file
    filename = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4()}_{filename}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
    file.save(file_path)

    # Virus scan - DISABLED FOR NOW
    security = 'pending'  # Just set to pending, skip scanning
# virus_result = clamav_scan(file_path)
# if virus_result is False:
#     os.remove(file_path)
#     return jsonify({'error': 'Malware detected in uploaded file'}), 400
# elif virus_result is True:
#     security = 'clean'
# else:
#     security = 'scan_unavailable'

    # Save app to database
    new_app = App(
        developer_id=current_user.id,
        name=name,
        description=description,
        category=category,
        file_path=file_path,
        status='pending',
        security_scan=security
    )
    db.session.add(new_app)
    db.session.commit()

    return jsonify({'message': 'App uploaded, pending review', 'scan_result': security}), 201

@app.route("/api/developer/myapps")
@login_required
def my_apps():
    apps = App.query.filter_by(developer_id=current_user.id)\
        .order_by(App.uploaded_at.desc()).all()

    return jsonify([{
        "id": a.id,
        "name": a.name,
        "status": a.status,
        "downloads": a.downloads,
        "uploaded": a.uploaded_at.isoformat()
    } for a in apps])

# ==================== ADMIN ROUTES ====================
@app.route('/api/admin/login', methods=['POST'])
@limiter.limit("10 per minute")
def admin_login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    secret = data.get('secret')
    bday = data.get('bday')
    death = data.get('death')

    # Find the admin user
    admin = User.query.filter_by(email=email, user_type='admin').first()
    if not admin:
        return jsonify({'error': 'Invalid credentials'}), 401

    # Check if account is locked
    if admin.locked_until and admin.locked_until > datetime.utcnow():
        remaining = (admin.locked_until - datetime.utcnow()).seconds // 60
        return jsonify({'error': f'Account locked. Try again in {remaining} minutes.'}), 403

    # Verify all fields
    password_ok = check_password_hash(admin.password_hash, password)
    secret_ok = check_password_hash(admin.secret_hash, secret) if admin.secret_hash else False
    bday_ok = check_password_hash(admin.birth_date_hash, bday) if admin.birth_date_hash else False
    death_ok = check_password_hash(admin.death_date_hash, death) if admin.death_date_hash else False

    if password_ok and secret_ok and bday_ok and death_ok:
        # Success
        admin.failed_attempts = 0
        admin.locked_until = None
        db.session.commit()
        login_user(admin)
        return jsonify({'message': 'Login successful'}), 200
    else:
        # Failed attempt
        admin.failed_attempts += 1
        if admin.failed_attempts >= 3:
            admin.locked_until = datetime.utcnow() + timedelta(days=7)
        db.session.commit()
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/admin/donations')
@login_required
@admin_required
def admin_get_donations():
    status = request.args.get('status', 'pending')
    donations = Donation.query.filter_by(status=status).order_by(Donation.created_at.desc()).all()

    return jsonify([{
        'id': d.id,
        'user_id': d.user_id,
        'amount': str(d.amount),
        'currency': d.currency,
        'proof_file': d.proof_file,
        'status': d.status,
        'created_at': d.created_at.isoformat()
    } for d in donations])

@app.route('/api/admin/donation/<int:donation_id>/confirm', methods=['POST'])
@login_required
@admin_required
def admin_confirm_donation(donation_id):
    donation = Donation.query.get_or_404(donation_id)
    donation.status = 'confirmed'
    donation.confirmed_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'message': 'Donation confirmed'})

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    return render_template('admin.html')

@app.route("/api/admin/pending")
@login_required
@admin_required
def pending_apps():
    apps = App.query.filter_by(status="pending").all()

    return jsonify([{
        "id": a.id,
        "name": a.name,
        "developer": a.developer.username,
        "uploaded": a.uploaded_at.isoformat()
    } for a in apps])

@app.route("/api/admin/approve/<int:app_id>", methods=["POST"])
@login_required
@admin_required
def approve_app(app_id):
    log_security_event('admin_action', current_user.id, {'action': 'approve_app', 'app_id': app_id})
    app_item = App.query.get_or_404(app_id)
    app_item.status = "approved"
    db.session.commit()
    return jsonify({"message": "Approved"})

@app.route("/api/admin/reject/<int:app_id>", methods=["POST"])
@login_required
@admin_required
def reject_app(app_id):
    app_item = App.query.get_or_404(app_id)
    app_item.status = "rejected"
    db.session.commit()
    return jsonify({"message": "Rejected"})

@app.route("/api/admin/stats")
@login_required
@admin_required
def admin_stats():
    total_apps = App.query.count()
    total_devs = User.query.filter_by(user_type="developer").count()
    total_downloads = db.session.query(db.func.sum(App.downloads)).scalar() or 0
    pending = App.query.filter_by(status="pending").count()

    cutoff = datetime.utcnow() - timedelta(minutes=10)
    active_downloaders = ActiveUser.query.filter(
        ActiveUser.last_seen >= cutoff,
        ActiveUser.user_type == "downloader"
    ).count()

    return jsonify({
        "total_apps": total_apps,
        "total_developers": total_devs,
        "total_downloads": total_downloads,
        "pending": pending,
        "active_downloaders": active_downloaders
    })

@app.route('/api/proof/<int:donation_id>')
@login_required
@admin_required
def get_proof(donation_id):
    donation = Donation.query.get_or_404(donation_id)
    return send_file(donation.proof_file, as_attachment=False)

# ==================== TRACKING ====================
@app.after_request
def track_user(response):
    if current_user.is_authenticated:
        update_active_user(current_user)
    return response

# ==================== LOGGING ====================
handler = RotatingFileHandler('logs/levonal.log', maxBytes=10000000, backupCount=5)
handler.setLevel(logging.INFO)
app.logger.addHandler(handler)

# ==================== START APPLICATION ====================
if __name__ == "__main__":
    # Check if we're in development mode
    if os.environ.get("FLASK_ENV") == "development":
        print("🚀 Starting in DEVELOPMENT mode")
        app.run(debug=True, host='127.0.0.1', port=5500)
    else:
        # In production, this file shouldn't be run directly
        # Use wsgi.py or run_production.py instead
        print("⚠️  For production, use: python wsgi.py")
        print("💡 Starting development server anyway...")
        app.run(debug=False, host='127.0.0.1', port=5500)