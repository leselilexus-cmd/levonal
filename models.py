# models.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    user_type = db.Column(db.String(20), nullable=False, default='downloader')  # downloader, developer, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    failed_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime, nullable=True)  
    secret_hash = db.Column(db.String(255), nullable=True)   # hashed secret answer
    birth_date_hash = db.Column(db.String(255), nullable=True)   # hashed birth date
    death_date_hash = db.Column(db.String(255), nullable=True)   # hashed death date

    # Relationships
    apps = db.relationship('App', backref='developer', lazy='dynamic', cascade='all, delete-orphan')
    downloads = db.relationship('Download', backref='user', lazy='dynamic')
    active_session = db.relationship('ActiveUser', backref='user', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.username}>'


class App(db.Model):
    __tablename__ = 'apps'

    id = db.Column(db.Integer, primary_key=True)
    developer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), nullable=True)
    file_path = db.Column(db.String(255), nullable=False)   # local path or S3 key
    status = db.Column(db.String(20), default='pending')    # pending, approved, rejected
    downloads = db.Column(db.Integer, default=0)
    security_scan = db.Column(db.String(20), default='pending')  # clean, suspicious, malware, pending
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    download_records = db.relationship('Download', backref='app', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<App {self.name}>'

class Download(db.Model):
    __tablename__ = 'downloads'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    app_id = db.Column(db.Integer, db.ForeignKey('apps.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # null if anonymous
    downloaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    ip_address = db.Column(db.String(45), nullable=True)   # IPv6 ready
    user_agent = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<Download app={self.app_id} at {self.downloaded_at}>'


class ActiveUser(db.Model):
    __tablename__ = 'active_users'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_type = db.Column(db.String(20), nullable=False)   # denormalized for quick queries

    def __repr__(self):
        return f'<ActiveUser {self.user_id} last_seen={self.last_seen}>'
        # models.py (add after existing models)

class Donation(db.Model):
    __tablename__ = 'donations'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # null if anonymous
    amount = db.Column(db.Numeric(10,2), nullable=False)  # e.g. 50.00
    currency = db.Column(db.String(3), default='ZAR')     # or your local currency
    proof_file = db.Column(db.String(255), nullable=True) # path to uploaded proof (PDF/IMG)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    confirmed_at = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f'<Donation {self.amount} {self.currency}>'
    
class Subscriber(db.Model):
    __tablename__ = 'subscribers'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # if user logged in
    subscribed_at = db.Column(db.DateTime, default=datetime.utcnow)
    confirmed = db.Column(db.Boolean, default=False)   # double opt‑in
    unsubscribe_token = db.Column(db.String(64), unique=True)
  
    def __repr__(self):
        return f"<Subscriber {self.email}>"