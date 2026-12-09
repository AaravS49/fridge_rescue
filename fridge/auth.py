from datetime import datetime, timezone

from flask import Blueprint, flash, redirect, render_template, session, url_for
from flask_login import UserMixin, current_user, login_required, login_user, logout_user
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from .database import get_db
from .forms import LoginForm, RegisterForm

auth = Blueprint("auth", __name__, url_prefix="/auth")


class User(UserMixin):
    def __init__(self, document):
        self.document = document
        self.id = str(document["_id"])
        self.name = document["name"]
        self.household_id = document.get("household_id")


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("inventory.dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        document = {
            "name": form.name.data.strip(),
            "email": form.email.data.strip().casefold(),
            "password_hash": generate_password_hash(form.password.data),
            "household_id": None,
            "created_at": datetime.now(timezone.utc),
        }
        try:
            result = get_db().users.insert_one(document)
        except DuplicateKeyError:
            form.email.errors.append("An account already uses that email.")
        else:
            document["_id"] = result.inserted_id
            session.clear()
            login_user(User(document))
            session.permanent = True
            return redirect(url_for("households.create"))
    return render_template("form.html", form=form, title="Create your account", subtitle="Keep your fridge in sync.", footer="Already have an account?", footer_url=url_for("auth.login"), footer_label="Log in")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("inventory.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        document = get_db().users.find_one({"email": form.email.data.strip().casefold()})
        if document and check_password_hash(document["password_hash"], form.password.data):
            session.clear()
            login_user(User(document))
            session.permanent = True
            return redirect(url_for("inventory.dashboard"))
        form.password.errors.append("Email or password is incorrect.")
    return render_template("form.html", form=form, title="Welcome back", subtitle="Your household's fridge is waiting.", footer="New to Fridge Rescue?", footer_url=url_for("auth.register"), footer_label="Create an account")


@auth.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("You are logged out.", "success")
    return redirect(url_for("home"))
