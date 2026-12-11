import os
import secrets
from datetime import date, timedelta
from threading import Lock

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFError, CSRFProtect
from pymongo.errors import PyMongoError

from .database import get_db

csrf = CSRFProtect()
login_manager = LoginManager()


def create_app(config=None):
    load_dotenv()
    # Vercel serves public/ from its CDN; Flask serves the same files locally.
    app = Flask(__name__, static_folder="../public", static_url_path="")
    secret_key = os.environ.get("SECRET_KEY")
    if os.environ.get("VERCEL") and not secret_key:
        raise RuntimeError("Set SECRET_KEY in the Vercel environment variables.")
    app.config.from_mapping(
        SECRET_KEY=secret_key or secrets.token_hex(32),
        MONGO_URI=os.environ.get("MONGO_URI", "mongodb://localhost:27017/"),
        MONGO_DB=os.environ.get("MONGO_DB", "fridge_rescue"),
        THEMEALDB_API_KEY=os.environ.get("THEMEALDB_API_KEY", "1"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    app.config.update(config or {})
    app.extensions["mongo_init_lock"] = Lock()
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to open your fridge."

    from .auth import User, auth
    from .households import households
    from .inventory import inventory
    from .recipes import recipes

    @login_manager.user_loader
    def load_user(user_id):
        from bson import ObjectId
        from bson.errors import InvalidId

        try:
            document = get_db().users.find_one({"_id": ObjectId(user_id)})
        except (InvalidId, TypeError):
            return None
        return User(document) if document else None

    app.register_blueprint(auth)
    app.register_blueprint(households)
    app.register_blueprint(inventory)
    app.register_blueprint(recipes)

    @app.context_processor
    def template_context():
        return {"today": date.today()}

    @app.template_filter("quantity")
    def format_quantity(value):
        return f"{value:g}"

    @app.get("/")
    def home():
        return render_template("home.html")

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template("error.html", title="Please reload the page", message="Your form expired or its security token was missing. Reload the page and try again."), 400

    @app.errorhandler(PyMongoError)
    def database_error(error):
        app.logger.error(
            "MongoDB request failed (%s, code=%s)",
            type(error).__name__,
            getattr(error, "code", None),
        )
        return render_template("error.html", title="Fridge temporarily unavailable", message="We could not reach the database. Please try again shortly.", hide_account=True), 503

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", title="Page not found", message="That page or item is unavailable."), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("error.html", title="Something went wrong", message="Please try again shortly.", hide_account=True), 500

    return app
