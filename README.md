# Fridge Rescue

A Flask and MongoDB app for a shared household fridge. Members add, edit, and remove ingredients, track their best-by dates, search TheMealDB by one ingredient, and save recipes with personal notes.

## Run locally

Use Python 3.11 or later. Open a terminal inside this folder.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` and copy the example with `Copy-Item .env.example .env`.

Copy the generated value into `SECRET_KEY` in `.env`. Set `MONGO_URI` to a running local MongoDB server or your MongoDB Atlas connection string. Replace the Atlas database-user credentials in the connection string and URL-encode special characters in its password. Configure Atlas network access for the machine connecting to it. `MONGO_DB=fridge_rescue` selects the database used by the app.

The example API key `1` is TheMealDB's documented educational key. Recipe requests use the single-ingredient V1 endpoint. Multiple-ingredient filtering uses a different service tier.

Start the app.

```bash
python app.py
```

Open http://127.0.0.1:5000. If another app uses port 5000, run `flask --app app run --port 5001` and open http://127.0.0.1:5001.

Register, create a household, and add your first ingredient. A roommate can register in another browser or private window, choose **Join a household**, and enter your invite code. Shared inventory changes appear on their next page load. One household is supported per account.

## Deployment on Vercel

The project exports a top-level `app` from `app.py`. The app factory configures the application during import. Database connections and index creation begin when a request first uses the database. Styles live in `public/style.css` so Vercel can serve them from its CDN, with a Flask fallback for local development.

1. Import your Git repository into Vercel as a Flask project. Set Root Directory to `final` if the project is nested as it is in this workspace. Use the default build settings. Vercel detects the Flask application through `app.py`.
2. Set `SECRET_KEY`, `MONGO_URI`, `MONGO_DB`, `THEMEALDB_API_KEY`, and `SESSION_COOKIE_SECURE=true` in the project's environment settings. Set the same values for any preview environment you use. Keep one stable secret across deployments so signed sessions remain valid.
3. Allow connections to Atlas from your hosting environment using its supported network-access configuration. A hosted deployment needs a MongoDB server it can reach.
4. Deploy with the Vercel dashboard or run `npx vercel@latest deploy --prod` from `final/` after signing in and linking the project. Open the hosted URL, complete the walkthrough below, and check that graders can open the landing page and create an account.

The project is prepared for deployment. A live URL must be created and verified separately to satisfy the handout's hosting requirement.

[Vercel Flask deployment documentation](https://vercel.com/docs/frameworks/backend/flask)

## Main routes

| Blueprint | Route | Purpose |
| --- | --- | --- |
| `auth` | `/auth/register` | Register and sign in |
| `auth` | `/auth/login` | Log in |
| `auth` | `/auth/logout` | Log out using POST |
| `households` | `/households/new` | Create a household |
| `households` | `/households/join` | Join with an invite code |
| `households` | `/households/` | View the invite code and members |
| `inventory` | `/fridge` | View, search, and filter the fridge |
| `inventory` | `/fridge/items/new` | Add an ingredient |
| `inventory` | `/fridge/items/<item_id>/edit` | Edit an ingredient |
| `inventory` | `/fridge/items/<item_id>/delete` | Remove an ingredient using POST |
| `recipes` | `/recipes` | Search recipes by one ingredient |
| `recipes` | `/recipes/<meal_id>` | View a recipe and save or update a note |
| `recipes` | `/recipes/saved` | View personal saved recipes |
| `recipes` | `/recipes/saved/<meal_id>/delete` | Remove a bookmark using POST |

The landing page, registration, and login are public. Household setup and recipe pages require a signed-in account. The household details and inventory pages also require household membership.

## Forms and proposal mapping

The four forms discussed in the proposal are implemented as follows.

- **Add an ingredient** collects its name, quantity, unit, and best-by date.
- **Edit an ingredient** updates those fields for an existing item.
- **Join a household** validates an invite code and adds the account to that household.
- **Save a recipe** bookmarks a recipe with an optional personal note.

Registration, login, and household creation provide additional forms. All state-changing forms include CSRF protection. Ingredient use can be reflected by editing its quantity.

The source uses four blueprints, each with at least two navigable routes. MongoDB stores accounts, households, inventory, and saved recipes. TheMealDB supplies recipe search, images, ingredients, and instructions. TheMealDB is distinct from the PokéAPI and OMDb integrations in the earlier course projects.

The six final writeup answers are in [FINAL_WRITEUP.md](FINAL_WRITEUP.md). Add the group members and live URL before submitting through Gradescope.

## MongoDB collections

| Collection | Fields |
| --- | --- |
| `users` | Name, normalized unique email, password hash, household ID, creation time |
| `households` | Name, unique invite code, creator's user ID, creation time |
| `items` | Household ID, ingredient name, quantity, unit, best-by date, creator ID, update time |
| `saved_recipes` | User ID, recipe ID, recipe snapshot, note, creation and update times |

Household membership is stored on each user. A conditional update assigns membership once, and household creation reuses the same record on retry. An invite becomes usable after the creator has joined. Inventory queries and writes include the signed-in user's household ID. Bookmarks are scoped to the signed-in user, with a unique index on the user and recipe pair. Best-by dates use `YYYY-MM-DD` strings. Timestamps use UTC. Date comparisons use the application server's current date.

## Three-account walkthrough

1. Register account A, create a household, and copy its invite code.
2. Add three ingredients with dates yesterday, today, and next week. Check date ordering and filters. Edit an ingredient and remove another.
3. Register account B in a separate browser session and join with A's code. Check that B sees and can edit the same inventory. Refresh A's page to see the change.
4. Create a third account with a separate household. Confirm its inventory starts empty and it cannot access an ingredient's edit URL from the first household.
5. Search for `spinach`, open a result, and save it with a note. Update the note. Confirm another user cannot see your bookmarks.
6. Log out and confirm the fridge redirects to login. Log in again and verify your data persists.
7. Repeat the walkthrough on the hosted URL.

## Local verification

A Chrome walkthrough used real MongoDB and live TheMealDB. It covered registration, case-insensitive login and duplicate-email validation, household creation and joining, shared inventory, cross-household access checks, inventory filtering and validation, recipe search and detail, private bookmarks, logout, and persistence after restarting Flask. Additional checks with real MongoDB covered concurrent household creation and joining, retried household creation, malformed recipe responses, and saved recipe access during a simulated outage.

## Source layout

- `app.py` exports the application and runs the local server.
- `fridge/__init__.py` creates and configures the Flask app.
- `fridge/database.py` initializes MongoDB and its indexes on demand.
- `fridge/auth.py`, `households.py`, `inventory.py`, and `recipes.py` contain the four blueprints.
- `fridge/forms.py` contains Flask-WTF forms and validation.
- `fridge/meals.py` handles TheMealDB requests and response normalization.
- `fridge/templates/` and `public/style.css` contain the interface.

TheMealDB documentation is at https://www.themealdb.com/api.php. The original assignment is at https://github.com/cmsc388jvercel-cyber/388jfall2026/blob/master/projects/final.md.
