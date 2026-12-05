# Sulit Route

Smart grocery route optimizer. Sulit Route helps shoppers plan a grocery trip on a budget: build a shopping list, set how much you want to spend, and see your estimated total before you leave home. Later increments add price comparison across participating stores and a recommended route.

Built with full-stack Django (templates) and PostgreSQL on Supabase.

## Features

### Account feature (PD1)
- Sign up with username, name, email and password (unique username and email, matching password confirmation, Django password hashing).
- Log in and log out. Pages that need an account redirect to the login page.
- Two roles: **Shopper** and **Admin**. Each role is sent to its own dashboard, and opening the other role's dashboard returns 403.
- Profile page where users view and edit their own name, email, contact number and photo. A theme setting (Default, Sepia, High contrast) saves automatically.

### Core feature: shopping list with budget (PD2)
- Shoppers create, view, edit and delete shopping lists. Each list has a name, a budget in pesos, an optional shopping date and notes.
- Add, edit, remove and tick off items (name, category, quantity, unit, price per unit).
- The list totals the items and compares them with the budget: amount left, percent used, and a warning when the list goes over budget.
- Items are grouped by category, like store aisles, and show how many are already in the cart.
- Records are linked to their owner (ForeignKey to User). Shoppers only see their own lists; other users get a 404.
- Admins see every shopper's lists read-only, plus totals on the admin dashboard.
- Validation: budget at least ₱1.00, unique list names per user, quantity above zero, no negative prices. Deletes are POST-only behind a confirm page.

## Tech stack
- Python 3.12+, Django 6.1
- PostgreSQL (Supabase)
- Django templates with one stylesheet (`static/css/app.css`)

## Setup

1. Clone the repository and create a virtual environment.
   ```bash
   git clone https://github.com/mayk-wazowski/SulitRoute-Dolores-Mike-G6.git
   cd SulitRoute-Dolores-Mike-G6
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Create a `.env` file in the project root with your Supabase database details (never commit this file):
   ```
   DB_NAME=postgres
   DB_USER=postgres.your-project-ref
   DB_PASSWORD=your-password
   DB_HOST=aws-0-ap-southeast-1.pooler.supabase.com
   DB_PORT=5432
   ```
3. Apply migrations and create an admin account.
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```
   A superuser gets the Admin role the first time they log in.
4. Run the server and open http://127.0.0.1:8000/.
   ```bash
   python manage.py runserver
   ```

## Main pages
| URL | Who | What |
| --- | --- | --- |
| `/accounts/register/`, `/accounts/login/` | Everyone | Sign up and log in |
| `/accounts/dashboard/` | Logged in | Sends you to your role's dashboard |
| `/accounts/profile/` | Logged in | Your profile and theme setting |
| `/lists/` | Shopper | Your shopping lists |
| `/lists/<id>/` | Owner, Admin | List items and budget |
| `/lists/all/` | Admin | Every shopper's lists, read-only |
| `/admin/` | Admin | Django admin |

## Branching
- `main`: stable code only.
- `develop`: integration branch.
- `feature/<name>`: one branch per feature, merged into `develop` through a pull request. `develop` is merged into `main` at the end of each increment.

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).
