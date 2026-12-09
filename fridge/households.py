import secrets
from datetime import datetime, timezone
from functools import wraps

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from pymongo.errors import DuplicateKeyError

from .database import get_db
from .forms import CreateHouseholdForm, JoinHouseholdForm

households = Blueprint("households", __name__, url_prefix="/households")


def household_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.household_id:
            flash("Create a household or join with an invite code first.", "info")
            return redirect(url_for("households.create"))
        return view(*args, **kwargs)
    return wrapped


def assign_household(household_id):
    """A single conditional write prevents two simultaneous joins per user."""
    result = get_db().users.update_one(
        {"_id": ObjectId(current_user.id), "household_id": None},
        {"$set": {"household_id": household_id}},
    )
    return result.modified_count == 1


@households.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if current_user.household_id:
        return redirect(url_for("households.details"))
    form = CreateHouseholdForm()
    if form.validate_on_submit():
        database = get_db()
        owner_id = ObjectId(current_user.id)
        document = {
            "name": form.name.data.strip(),
            "invite_code": secrets.token_hex(5).upper(),
            "owner_id": owner_id,
            "created_at": datetime.now(timezone.utc),
        }
        # Reuse the same household on retry, including after an interrupted write.
        try:
            database.households.update_one(
                {"_id": owner_id}, {"$setOnInsert": document}, upsert=True
            )
        except DuplicateKeyError:
            if not database.households.find_one({"_id": owner_id}):
                flash("Please submit again to generate a fresh invite code.", "info")
                return redirect(url_for("households.create"))
        if assign_household(owner_id):
            flash("Household created. Share the invite code with your roommates.", "success")
        else:
            owner = database.users.find_one({"_id": owner_id}, {"household_id": 1})
            if owner["household_id"] != owner_id:
                database.households.delete_one({"_id": owner_id})
        return redirect(url_for("households.details"))
    return render_template("form.html", form=form, title="Start a shared fridge", subtitle="Choose a name for your household.", footer="Have an invite code?", footer_url=url_for("households.join"), footer_label="Join a household")


@households.route("/join", methods=["GET", "POST"])
@login_required
def join():
    if current_user.household_id:
        return redirect(url_for("households.details"))
    form = JoinHouseholdForm()
    if form.validate_on_submit():
        database = get_db()
        household = database.households.find_one({"invite_code": form.invite_code.data.upper()})
        # An invite becomes usable once the creator is a member of that household.
        if household and database.users.find_one(
            {"_id": household["owner_id"], "household_id": household["_id"]}, {"_id": 1}
        ):
            if assign_household(household["_id"]):
                flash("Your household is ready.", "success")
            return redirect(url_for("inventory.dashboard"))
        form.invite_code.errors.append("That invite code was not found.")
    return render_template("form.html", form=form, title="Join a household", subtitle="Enter the 10-character code your roommate shared.", footer="Starting a new household?", footer_url=url_for("households.create"), footer_label="Create one")


@households.get("/")
@household_required
def details():
    database = get_db()
    household = database.households.find_one({"_id": current_user.household_id})
    if not household:
        abort(404)
    members = list(database.users.find({"household_id": household["_id"]}, {"name": 1}).sort("name", 1))
    return render_template("household.html", household=household, members=members)
