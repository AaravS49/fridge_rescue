# CMSC 388J Final Writeup

**Project** — Fridge Rescue

**Group members** — [Enter all group members’ full names.]

## 1. Project idea

Fridge Rescue helps roommates track a shared fridge and use ingredients before their best-by dates. The fridge dashboard sorts ingredients by date and lets roommates search by name or filter by date. They can search for recipes using one ingredient they already have and save recipes with personal notes.

## 2. Functionality for logged-in users

Users can create a household or join with an invite code, view the household’s members and code, and manage its shared ingredients. Signed-in users can also search recipes and manage their personal bookmarks. Each account belongs to one household. Only household members can access its inventory, and only the user who saved a recipe can see their bookmark and note.

## 3. Forms

- **Add an ingredient** records its name, quantity, unit, and best-by date.
- **Edit an ingredient** updates those fields for an existing item.
- **Join a household** checks an invite code and assigns the account to that household.
- **Save a recipe** creates or updates a personal bookmark with an optional note.

Registration, login, and household creation are additional forms. Joining a household replaced the proposed form for recording ingredient use. Users can record quantity changes through the edit form.

## 4. Blueprints and routes

| Blueprint | Routes |
| --- | --- |
| `auth` | `/auth/register` creates an account and signs the user in. `/auth/login` signs in returning users. |
| `households` | `/households/new` creates a household. `/households/join` accepts an invite code. `/households/` shows the invite code and members. |
| `inventory` | `/fridge` shows and filters the inventory. `/fridge/items/new` adds an ingredient. `/fridge/items/<item_id>/edit` edits an ingredient. |
| `recipes` | `/recipes` searches by ingredient. `/recipes/<meal_id>` shows a recipe and accepts a bookmark note. `/recipes/saved` lists personal bookmarks. |

## 5. MongoDB

The `users` collection stores names, normalized email addresses, password hashes, and household memberships. The `households` collection stores household names, invite codes, and creators. The `items` collection stores each household’s ingredients, quantities, units, and best-by dates. The `saved_recipes` collection stores a recipe snapshot and note for each user and recipe pair. Saved snapshots keep recipe details accessible if the API is unavailable.

## 6. Additional API

Fridge Rescue uses TheMealDB V1 through Requests. The ingredient filter finds recipes based on one ingredient, and the recipe detail endpoint provides a photo, ingredients, measurements, and instructions. Users can start a search from their fridge or type an ingredient on the recipe page. TheMealDB is distinct from the PokéAPI and OMDb integrations in the earlier course projects.

**Hosted URL** — [Enter the public URL after deployment and verification.]
