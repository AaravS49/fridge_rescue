from datetime import date, datetime, timedelta, timezone

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from .database import get_db
from .forms import DeleteForm, IngredientForm
from .households import household_required

inventory = Blueprint("inventory", __name__, url_prefix="/fridge")


def get_item(item_id):
    try:
        object_id = ObjectId(item_id)
    except (InvalidId, TypeError):
        abort(404)
    # Scope every read and write to the authenticated user's household.
    item = get_db().items.find_one({"_id": object_id, "household_id": current_user.household_id})
    if not item:
        abort(404)
    return item


@inventory.get("")
@household_required
def dashboard():
    database = get_db()
    household = database.households.find_one({"_id": current_user.household_id})
    if not household:
        abort(404)
    items = list(database.items.find({"household_id": current_user.household_id}).sort([("best_by", 1), ("name", 1)]))
    today = date.today()
    soon = today + timedelta(days=3)
    for item in items:
        best_by = date.fromisoformat(item["best_by"])
        item["days_left"] = (best_by - today).days
        item["status"] = "past" if best_by < today else "soon" if best_by <= soon else "later"
    counts = {"total": len(items), "soon": sum(item["status"] == "soon" for item in items), "past": sum(item["status"] == "past" for item in items)}
    query = request.args.get("q", "").strip()[:80]
    selected_status = request.args.get("status", "all")
    if selected_status not in {"all", "soon", "past", "later"}:
        selected_status = "all"
    visible_items = [item for item in items if query.casefold() in item["name"].casefold() and (selected_status == "all" or item["status"] == selected_status)]
    return render_template("dashboard.html", household=household, items=visible_items, counts=counts, query=query, selected_status=selected_status)


@inventory.route("/items/new", methods=["GET", "POST"])
@household_required
def add():
    form = IngredientForm()
    if form.validate_on_submit():
        get_db().items.insert_one({
            "household_id": current_user.household_id,
            "name": form.name.data.strip(),
            "quantity": float(form.quantity.data),
            "unit": form.unit.data,
            "best_by": form.best_by.data.isoformat(),
            "created_by": ObjectId(current_user.id),
            "updated_at": datetime.now(timezone.utc),
        })
        flash("Ingredient added to the shared fridge.", "success")
        return redirect(url_for("inventory.dashboard"))
    return render_template("form.html", form=form, title="Add an ingredient", subtitle="Enter the amount you have and the date on its label.", footer_url=url_for("inventory.dashboard"), footer_label="Back to fridge")


@inventory.route("/items/<item_id>/edit", methods=["GET", "POST"])
@household_required
def edit(item_id):
    item = get_item(item_id)
    values = {**item, "best_by": date.fromisoformat(item["best_by"])}
    form = IngredientForm(data=values)
    if form.validate_on_submit():
        result = get_db().items.update_one(
            {"_id": item["_id"], "household_id": current_user.household_id},
            {"$set": {"name": form.name.data.strip(), "quantity": float(form.quantity.data), "unit": form.unit.data, "best_by": form.best_by.data.isoformat(), "updated_at": datetime.now(timezone.utc)}},
        )
        if not result.matched_count:
            abort(404)
        flash("Ingredient updated.", "success")
        return redirect(url_for("inventory.dashboard"))
    return render_template("form.html", form=form, title="Edit ingredient", subtitle="Update the amount or details for your household.", footer_url=url_for("inventory.dashboard"), footer_label="Back to fridge")


@inventory.post("/items/<item_id>/delete")
@household_required
def delete(item_id):
    form = DeleteForm()
    if not form.validate_on_submit():
        abort(400)
    item = get_item(item_id)
    get_db().items.delete_one({"_id": item["_id"], "household_id": current_user.household_id})
    flash("Ingredient removed.", "success")
    return redirect(url_for("inventory.dashboard"))
