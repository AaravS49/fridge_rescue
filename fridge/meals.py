from urllib.parse import urlparse

import requests
from flask import current_app


class MealServiceError(Exception):
    pass


def fetch_meals(endpoint, parameters):
    key = current_app.config["THEMEALDB_API_KEY"]
    try:
        response = requests.get(f"https://www.themealdb.com/api/json/v1/{key}/{endpoint}.php", params=parameters, timeout=(3, 7))
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as error:
        raise MealServiceError("Recipe search is temporarily unavailable. Please try again shortly.") from error
    if not isinstance(payload, dict) or "meals" not in payload:
        raise MealServiceError("Recipe search returned an unexpected response. Please try again.")
    meals = payload.get("meals")
    if meals is None:
        return []
    if not isinstance(meals, list) or any(not isinstance(meal, dict) for meal in meals):
        raise MealServiceError("Recipe search returned an unexpected response. Please try again.")
    return meals


def image_url(value):
    if not isinstance(value, str):
        return ""
    try:
        parsed = urlparse(value)
    except ValueError:
        return ""
    if parsed.scheme == "https" and parsed.hostname in {"www.themealdb.com", "themealdb.com"}:
        return value
    return ""


def normalize_meal(document):
    ingredients = []
    for number in range(1, 21):
        name = str(document.get(f"strIngredient{number}") or "").strip()
        measure = str(document.get(f"strMeasure{number}") or "").strip()
        if name:
            ingredients.append({"name": name, "measure": measure})
    return {
        "meal_id": str(document.get("idMeal", "")),
        "name": str(document.get("strMeal") or "Untitled recipe"),
        "image": image_url(document.get("strMealThumb")),
        "category": str(document.get("strCategory") or ""),
        "ingredients": ingredients,
        "instructions": str(document.get("strInstructions") or "Instructions unavailable."),
    }


def lookup_meal(meal_id):
    meals = fetch_meals("lookup", {"i": meal_id})
    if not meals:
        return None
    meal = normalize_meal(meals[0])
    return meal if meal["meal_id"] == meal_id else None
