import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)

    database_url = os.environ.get("DATABASE_URL", "sqlite:///water_service.db")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret"),
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        REMEMBER_COOKIE_HTTPONLY=True,
    )

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "main.login"
    login_manager.login_message_category = "info"

    from app.routes import main
    app.register_blueprint(main)

    with app.app_context():
        db.create_all()
        seed_machines()

    return app

def seed_machines():
    from app.models import Machine
    if Machine.query.count() == 0:
        samples = [
            Machine(name="AquaPure RO+UV", brand="AquaPure", purifier_type="RO + UV",
                    description="Multi-stage purification for everyday home use.", price=12999, active=True),
            Machine(name="ClearWave UV+UF", brand="ClearWave", purifier_type="UV + UF",
                    description="Compact purifier for suitable municipal water sources.", price=8499, active=True),
            Machine(name="PureFlow RO", brand="PureFlow", purifier_type="RO",
                    description="Reverse-osmosis purifier with sediment and carbon stages.", price=9999, active=True),
            Machine(name="Replacement Filter Kit", brand="Universal", purifier_type="Filter kit",
                    description="Replacement filter set. Final price depends on compatibility.", price=499, active=True),
        ]
        db.session.add_all(samples)
        db.session.commit()
