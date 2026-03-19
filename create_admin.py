from app import app, db
from models import User
from werkzeug.security import generate_password_hash

ADMIN_USERNAME = "Admin"
ADMIN_EMAIL = "levonalapps925@yahoo.com"
ADMIN_PASSWORD = "X1GNINC0RR3CT!!!"
ADMIN_SECRET = "s@ymyn@m3!"
ADMIN_BDAY = "31-10-2006"
ADMIN_DEATH = "31-08-2016"

with app.app_context():
    # Check if admin exists
    existing = User.query.filter_by(username=ADMIN_USERNAME).first()
    
    if existing:
        print("Admin already exists.")
    else:
        # Create admin - FIX: Don't hash the email!
        admin = User(
            username=ADMIN_USERNAME,
            email=ADMIN_EMAIL,  # <-- FIXED: Don't hash this
            password_hash=generate_password_hash(ADMIN_PASSWORD),
            secret_hash=generate_password_hash(ADMIN_SECRET),
            birth_date_hash=generate_password_hash(ADMIN_BDAY),
            death_date_hash=generate_password_hash(ADMIN_DEATH),
            user_type="admin",
            failed_attempts=0,
            locked_until=None
        )
        db.session.add(admin)
        db.session.commit()
        print("Admin created successfully.")