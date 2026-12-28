from datetime import datetime, date
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import func
from app import db
from app.models import User, Machine, Purifier, ServiceBooking, Message

main = Blueprint("main", __name__)

TIME_SLOTS = ["09:00 AM - 11:00 AM", "11:00 AM - 01:00 PM",
              "02:00 PM - 04:00 PM", "04:00 PM - 06:00 PM"]
PROBLEMS = ["Water not coming", "Water leakage", "Bad water taste",
            "Low water flow", "Filter replacement", "Motor problem",
            "General maintenance", "Other issue"]

def role_required(role):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator

@main.route("/")
def index():
    return render_template("index.html", machines=Machine.query.filter_by(active=True).all())

@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        if not name or not email or len(password) < 8:
            flash("Enter your name and email, and use a password with at least 8 characters.", "error")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
        else:
            user = User(name=name, email=email, phone=phone, address=address, role="customer")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome! Your customer account is ready.", "success")
            return redirect(url_for("main.customer_dashboard"))
    return render_template("register.html")

@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            return redirect(url_for("main.provider_dashboard" if user.role == "provider" else "main.customer_dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")

@main.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.index"))

@main.route("/customer")
@role_required("customer")
def customer_dashboard():
    purifiers = Purifier.query.filter_by(customer_id=current_user.id).all()
    bookings = ServiceBooking.query.filter_by(customer_id=current_user.id).order_by(ServiceBooking.created_at.desc()).all()
    messages = Message.query.filter(
        (Message.sender_id == current_user.id) | (Message.recipient_id == current_user.id)
    ).order_by(Message.created_at.desc()).limit(8).all()
    return render_template("customer_dashboard.html", purifiers=purifiers, bookings=bookings, messages=messages)

@main.route("/purifiers/add", methods=["GET", "POST"])
@role_required("customer")
def add_purifier():
    if request.method == "POST":
        brand = request.form.get("brand", "").strip()
        model_name = request.form.get("model_name", "").strip()
        serial = request.form.get("serial_number", "").strip()
        machine_id = request.form.get("machine_id") or None
        if not brand:
            flash("Please enter your purifier brand.", "error")
        else:
            purifier = Purifier(customer_id=current_user.id, brand=brand, model_name=model_name,
                                serial_number=serial, machine_id=int(machine_id) if machine_id else None)
            db.session.add(purifier)
            db.session.commit()
            flash("Purifier added. Book your first service whenever you need it.", "success")
            return redirect(url_for("main.customer_dashboard"))
    return render_template("add_purifier.html", machines=Machine.query.filter_by(active=True).all())

@main.route("/book", methods=["GET", "POST"])
@role_required("customer")
def book_service():
    purifiers = Purifier.query.filter_by(customer_id=current_user.id).all()
    if not purifiers:
        flash("Add your water purifier before booking a service.", "info")
        return redirect(url_for("main.add_purifier"))
    if request.method == "POST":
        try:
            purifier_id = int(request.form.get("purifier_id"))
            service_date = date.fromisoformat(request.form.get("service_date", ""))
        except (TypeError, ValueError):
            flash("Choose a valid purifier and service date.", "error")
            return redirect(url_for("main.book_service"))
        slot = request.form.get("time_slot", "")
        purifier = Purifier.query.filter_by(id=purifier_id, customer_id=current_user.id).first_or_404()
        if service_date < date.today() or slot not in TIME_SLOTS:
            flash("Choose a future date and a valid time slot.", "error")
        else:
            conflict = ServiceBooking.query.filter_by(service_date=service_date, time_slot=slot).filter(
                ServiceBooking.status.in_(["pending", "accepted", "in_progress"])
            ).count()
            if conflict >= 3:
                flash("That time slot is currently full. Please choose another slot.", "error")
            else:
                booking = ServiceBooking(customer_id=current_user.id, purifier_id=purifier.id,
                    problem=request.form.get("problem", "Other issue"),
                    description=request.form.get("description", "").strip(),
                    service_date=service_date, time_slot=slot)
                if booking.problem not in PROBLEMS:
                    booking.problem = "Other issue"
                db.session.add(booking)
                db.session.commit()
                flash("Your service request has been submitted.", "success")
                return redirect(url_for("main.customer_dashboard"))
    return render_template("book_service.html", purifiers=purifiers, slots=TIME_SLOTS, problems=PROBLEMS, today=date.today().isoformat())

@main.route("/provider")
@role_required("provider")
def provider_dashboard():
    today = date.today()
    bookings = ServiceBooking.query.order_by(ServiceBooking.service_date.asc(), ServiceBooking.created_at.desc()).all()
    todays = [b for b in bookings if b.service_date == today and b.status != "cancelled"]
    pending = ServiceBooking.query.filter_by(status="pending").count()
    completed = ServiceBooking.query.filter_by(status="completed").count()
    unread = Message.query.filter_by(recipient_id=current_user.id, read_at=None).count()
    messages = Message.query.order_by(Message.created_at.desc()).limit(8).all()
    return render_template("provider_dashboard.html", bookings=bookings, todays=todays, now_date=today.strftime("%d %b %Y"),
                           pending=pending, completed=completed, unread=unread, messages=messages)

@main.route("/provider/booking/<int:booking_id>", methods=["POST"])
@role_required("provider")
def update_booking(booking_id):
    booking = ServiceBooking.query.get_or_404(booking_id)
    status = request.form.get("status")
    allowed = ["accepted", "in_progress", "completed", "cancelled"]
    if status not in allowed:
        abort(400)
    booking.status = status
    booking.provider_note = request.form.get("provider_note", "").strip()
    cost = request.form.get("estimated_cost", "").strip()
    if cost:
        try:
            booking.estimated_cost = max(float(cost), 0)
        except ValueError:
            flash("Cost must be a valid number.", "error")
            return redirect(url_for("main.provider_dashboard"))
    if status == "completed" and booking.completed_at is None:
        booking.completed_at = datetime.utcnow()
    db.session.commit()
    flash("Booking updated. A 90-day maintenance cycle starts on completion.", "success")
    return redirect(url_for("main.provider_dashboard"))

@main.route("/provider/machines", methods=["GET", "POST"])
@role_required("provider")
def manage_machines():
    if request.method == "POST":
        try:
            machine = Machine(name=request.form["name"].strip(), brand=request.form["brand"].strip(),
                purifier_type=request.form["purifier_type"].strip(),
                description=request.form.get("description", "").strip(),
                price=max(float(request.form.get("price", 0)), 0), active=True)
            db.session.add(machine)
            db.session.commit()
            flash("Machine added to catalogue.", "success")
            return redirect(url_for("main.manage_machines"))
        except (KeyError, ValueError):
            flash("Please enter valid machine details and price.", "error")
    return render_template("machines.html", machines=Machine.query.order_by(Machine.id.desc()).all())

@main.route("/message", methods=["GET", "POST"])
@login_required
def send_message():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        body = request.form.get("body", "").strip()
        recipient_id = request.form.get("recipient_id")
        if current_user.role == "customer":
            recipient = User.query.filter_by(role="provider").first()
        else:
            recipient = User.query.filter_by(id=recipient_id, role="customer").first() if recipient_id else None
        if recipient and subject and body:
            db.session.add(Message(sender_id=current_user.id, recipient_id=recipient.id, subject=subject, body=body))
            db.session.commit()
            flash("Message sent.", "success")
            return redirect(url_for("main.provider_dashboard" if current_user.role == "provider" else "main.customer_dashboard"))
        flash("A provider/customer, subject and message are required.", "error")
    customers = User.query.filter_by(role="customer").order_by(User.name.asc()).all() if current_user.role == "provider" else []
    return render_template("message.html", customers=customers)

@main.route("/messages/<int:message_id>/read", methods=["POST"])
@login_required
def read_message(message_id):
    message = Message.query.filter_by(id=message_id, recipient_id=current_user.id).first_or_404()
    message.read_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for("main.provider_dashboard" if current_user.role == "provider" else "main.customer_dashboard"))

@main.route("/setup-provider", methods=["GET", "POST"])
def setup_provider():
    # One-time bootstrap: only works when no provider account exists.
    if User.query.filter_by(role="provider").first():
        abort(404)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        setup_key = request.form.get("setup_key", "")
        expected = __import__("os").environ.get("PROVIDER_SETUP_KEY", "")
        if not expected or setup_key != expected:
            flash("Set PROVIDER_SETUP_KEY in your environment and enter the same key.", "error")
        elif not name or not email or len(password) < 8 or User.query.filter_by(email=email).first():
            flash("Check the details. Password must contain at least 8 characters.", "error")
        else:
            provider = User(name=name, email=email, role="provider")
            provider.set_password(password)
            db.session.add(provider)
            db.session.commit()
            flash("Provider account created. Please sign in.", "success")
            return redirect(url_for("main.login"))
    return render_template("setup_provider.html")
