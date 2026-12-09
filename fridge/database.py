from flask import current_app
from pymongo import ASCENDING, MongoClient


def get_db():
    """Open the database lazily so deployment imports do not contact MongoDB."""
    app = current_app
    if "mongo_db" in app.extensions:
        return app.extensions["mongo_db"]
    with app.extensions["mongo_init_lock"]:
        if "mongo_db" not in app.extensions:
            if "mongo_client" not in app.extensions:
                app.extensions["mongo_client"] = MongoClient(
                    app.config["MONGO_URI"], connect=False, serverSelectionTimeoutMS=5000, timeoutMS=8000
                )
            database = app.extensions["mongo_client"][app.config["MONGO_DB"]]
            database.users.create_index("email", unique=True)
            database.households.create_index("invite_code", unique=True)
            database.items.create_index([("household_id", ASCENDING), ("best_by", ASCENDING)])
            database.items.create_index([("household_id", ASCENDING), ("best_by", ASCENDING), ("name", ASCENDING)])
            database.users.create_index("household_id")
            database.saved_recipes.create_index([("user_id", ASCENDING), ("meal_id", ASCENDING)], unique=True)
            app.extensions["mongo_db"] = database
    return app.extensions["mongo_db"]
