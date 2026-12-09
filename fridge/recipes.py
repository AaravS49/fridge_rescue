from datetime import datetime, timezone

from bson import ObjectId
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from pymongo.errors import DuplicateKeyError

from .database import get_db
from .forms import DeleteForm, SaveRecipeForm
from .meals import MealServiceError, fetch_meals, image_url, lookup_meal

recipes = Blueprint("recipes", __name__, url_prefix="/recipes")


def validate_meal_id(meal_id):
    if not meal_id.isascii() or not meal_id.isdigit() or len(meal_id) > 12:
        abort(404)


@recipes.get("")
@login_required
def search():
    ingredient = request.args.get("ingredient", "").strip()[:80]
    results = []
    error = None
    if ingredient:
        try:
            documents = fetch_meals("filter", {"i": ingredient.replace(" ", "_")})
            for document in documents:
                meal_id = str(document.get("idMeal", ""))
                if meal_id.isascii() and meal_id.isdigit() and len(meal_id) <= 12:
                    results.append({"meal_id": meal_id, "name": str(document.get("strMeal") or "Untitled recipe"), "image": image_url(document.get("strMealThumb"))})
        except MealServiceError as exception:
            error = str(exception)
    return render_template("recipes.html", ingredient=ingredient, results=results, error=error)


@recipes.get("/saved")
@login_required
def saved():
    bookmarks = list(get_db().saved_recipes.find({"user_id": ObjectId(current_user.id)}).sort("updated_at", -1))
    return render_template("saved.html", bookmarks=bookmarks)


@recipes.route("/<meal_id>", methods=["GET", "POST"])
@login_required
def detail(meal_id):
    validate_meal_id(meal_id)
    database = get_db()
    query = {"user_id": ObjectId(current_user.id), "meal_id": meal_id}
    bookmark = database.saved_recipes.find_one(query)
    form = SaveRecipeForm(data={"note": bookmark.get("note", "") if bookmark else ""})
    try:
        meal = lookup_meal(meal_id)
    except MealServiceError as exception:
        if bookmark:
            meal = bookmark["recipe"]
            flash("Showing your saved recipe while the recipe service is unavailable.", "info")
        else:
            return render_template("error.html", title="Recipe temporarily unavailable", message=str(exception)), 502
    if not meal and bookmark:
        meal = bookmark["recipe"]
        flash("Showing your saved copy. The original recipe is no longer available.", "info")
    if not meal:
        abort(404)
    if form.validate_on_submit():
        changes = {"recipe": meal, "note": (form.note.data or "").strip(), "updated_at": datetime.now(timezone.utc)}
        try:
            database.saved_recipes.update_one(query, {"$set": changes, "$setOnInsert": {"created_at": datetime.now(timezone.utc)}}, upsert=True)
        except DuplicateKeyError:
            # A simultaneous first save may have created the unique bookmark.
            database.saved_recipes.update_one(query, {"$set": changes})
        flash("Recipe saved.", "success")
        return redirect(url_for("recipes.saved"))
    return render_template("recipe_detail.html", meal=meal, form=form, is_saved=bool(bookmark))


@recipes.post("/saved/<meal_id>/delete")
@login_required
def delete(meal_id):
    validate_meal_id(meal_id)
    form = DeleteForm()
    if not form.validate_on_submit():
        abort(400)
    get_db().saved_recipes.delete_one({"user_id": ObjectId(current_user.id), "meal_id": meal_id})
    flash("Recipe removed from your saved list.", "success")
    return redirect(url_for("recipes.saved"))
