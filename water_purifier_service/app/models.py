from datetime import datetime, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), default="")
    address = db.Column(db.Text, default="")
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Machine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    brand = db.Column(db.String(80), nullable=False)
    purifier_type = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, default="")
    price = db.Column(db.Float, nullable=False, default=0)
    active = db.Column(db.Boolean, default=True)

class Purifier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    machine_id = db.Column(db.Integer, db.ForeignKey("machine.id"), nullable=True)
    brand = db.Column(db.String(80), nullable=False)
    model_name = db.Column(db.String(120), default="")
    serial_number = db.Column(db.String(100), default="")
    installed_on = db.Column(db.Date, nullable=True)
    customer = db.relationship("User", backref="purifiers")
    machine = db.relationship("Machine")

    @property
    def latest_completed_service(self):
        return ServiceBooking.query.filter_by(
            purifier_id=self.id, status="completed"
        ).order_by(ServiceBooking.completed_at.desc()).first()

    @property
    def next_service_date(self):
        last = self.latest_completed_service
        return (last.completed_at.date() + timedelta(days=90)) if last and last.completed_at else None

    @property
    def days_remaining(self):
        due = self.next_service_date
        return max((due - datetime.utcnow().date()).days, 0) if due else None

class ServiceBooking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    purifier_id = db.Column(db.Integer, db.ForeignKey("purifier.id"), nullable=False)
    problem = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    service_date = db.Column(db.Date, nullable=False)
    time_slot = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(30), default="pending", nullable=False)
    provider_note = db.Column(db.Text, default="")
    estimated_cost = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    customer = db.relationship("User", backref="bookings")
    purifier = db.relationship("Purifier", backref="bookings")

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    subject = db.Column(db.String(140), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    read_at = db.Column(db.DateTime, nullable=True)
    sender = db.relationship("User", foreign_keys=[sender_id])
    recipient = db.relationship("User", foreign_keys=[recipient_id])
