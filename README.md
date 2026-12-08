# Lost & Found Board

A web application where people post items they lost or found. When a lost post and a found post look alike (same category and area, similar words and dates), the app creates a match and emails both owners. Users can also set alerts, message each other about a post, and report bad posts to moderators.

Built for the SoftUni Django Advanced regular exam, December 2026.

**Live site:** https://lost-and-found-board-v03x.onrender.com
The site runs on Render's free plan. If nobody has visited for 15 minutes it goes to sleep, and the first request after that can take up to a minute. The background worker sleeps with it.

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Moderator | `demomoderator@example.com` | `^@BJ%5gzxNqF$7wv!JdS` |
| Normal user | `demouser@example.com` | `Cq!*Z*U8Ufr5hj6S!*d&` |

The Django admin is at `/admin/`. It uses a separate admin account that is not listed here.

## Features

**Everyone (not logged in):** browse and search posts (with sorting and filters), open a post, view profiles, use the public API, see custom 404, 403 and 500 pages.

**Users:** register and log in with an email, create, edit and delete their own lost or found posts (with a photo), see their matches and mark them as accepted or rejected, create and edit alerts (category, areas, keywords), message the owner of a post, edit or delete their own messages, edit their profile, and report posts.

**Moderators (group):** a moderation queue with reports, the ability to handle reports and hide posts, and a list of all matches.

**Background work (Celery):**
- `find_matches` runs after every new post and creates matches using a scoring system (shared tags, title words, date closeness, with a threshold of 40).
- `notify_alerts` emails the owners of alerts that fit a new post.
- `archive_old_posts` runs once a day (Celery beat) and closes old posts.

Emails use Django's console backend, so on the live site they appear in the Render logs, not in a mailbox.

## Apps and models

| App | Models |
|---|---|
| accounts | `AppUser` (extends `AbstractUser`, login by email), `Profile` (one-to-one with the user) |
| locations | `Area` |
| posts | `TimeStampedModel` (abstract base), `Category`, `Tag`, `Post` (lost or found, many-to-many with `Tag`), `Report` |
| matches | `Match`, `Alert` |
| messaging | `Conversation`, `Message` |
| api | serializers, permissions and views for the REST API |

Relations: `Post` has foreign keys to `AppUser`, `Category` and `Area` and a many-to-many to `Tag`. `Match` links a lost `Post` and a found `Post`. `Alert` has a many-to-many to `Area`. `Conversation` links two users and a `Post`, and holds `Message` rows.

## Tech stack

Django 6.1, Django REST Framework, PostgreSQL 17, Celery with Redis (Valkey on Render), Bootstrap 5, WhiteNoise for static files, Cloudinary for uploaded photos in production, Gunicorn.

## Run it locally

You need Python 3.13 or newer, Docker, and Git.

1. Clone and enter the folder:
   ```
   git clone https://github.com/niksata-ivanovw/lost-and-found-board.git
   cd lost-and-found-board
   ```
2. Create and activate a virtual environment, then install:
   ```
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Start PostgreSQL and Redis in Docker:
   ```
   docker run -d --name lostfound-db -e POSTGRES_USER=lostfound -e POSTGRES_PASSWORD=lostfound -e POSTGRES_DB=lostfound -p 5433:5432 -v lostfound-data:/var/lib/postgresql/data postgres:17
   docker run -d --name lostfound-redis -p 6379:6379 redis:7-alpine
   ```
   Redis is only needed to see background matching. The site itself runs without it.
4. Copy the example settings and fill them in:
   ```
   cp .env.example .env
   ```
   The default values already match the Docker commands in step 3, so the copied `.env` works as it is. You can change `SECRET_KEY` to any long random string if you like, but it is not required for running locally. See the table below.
5. Prepare the database:
   ```
   python manage.py migrate
   python manage.py setup_groups
   python manage.py seed_data
   python manage.py createsuperuser
   ```
   `setup_groups` creates the Users and Moderators groups. `seed_data` adds sample categories, areas and tags.
6. Run the site:
   ```
   python manage.py runserver
   ```
   Open http://127.0.0.1:8000
7. In a second terminal (same virtual environment), run the background worker and scheduler:
   ```
   celery -A config worker --beat --loglevel=info
   ```
   Emails are printed in this terminal.

## Environment variables

Copy `.env.example` to `.env`. It is never committed.

| Variable | Purpose | Example |
|---|---|---|
| `SECRET_KEY` | Django secret key | a long random string |
| `DEBUG` | `True` locally. Leave unset in production | `True` |
| `ALLOWED_HOSTS` | Comma-separated hosts | `localhost,127.0.0.1` |
| `CSRF_TRUSTED_ORIGINS` | Only needed when deployed | empty |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Local PostgreSQL | `lostfound`, `lostfound`, your password, `localhost`, `5433` |
| `DATABASE_URL` | If set, replaces the `DB_*` values (Render sets it) | not set locally |
| `CELERY_BROKER_URL` | Redis address | `redis://localhost:6379/0` |
| `SITE_URL` | Used for links in emails | `http://127.0.0.1:8000` |
| `CLOUDINARY_URL` | Photo storage in production. Leave unset locally, photos then go to `media/` | not set locally |

## Tests

```
python manage.py test
```
There are 74 tests across all apps: models, forms, views, permissions, the REST API and the Celery tasks (the tasks are tested with the broker mocked, so Redis is not needed).

Coverage, optionally:
```
pip install coverage
coverage run manage.py test
coverage report
```

## REST API

Base path `/api/`. The browsable API and a short description are at `/api/`.

| Method and path | What it does | Access |
|---|---|---|
| `GET /api/posts/` | List open posts. Filters: `kind`, `category` (slug), `area` (id), `q` (search text). Paginated | Anyone |
| `POST /api/posts/` | Create a post | Logged in |
| `GET /api/posts/<id>/` | Post detail | Anyone |
| `PUT` or `PATCH` or `DELETE /api/posts/<id>/` | Change or delete a post | Owner only |
| `GET /api/my-matches/` | Your matches | Logged in |

## Deployment (Render, free plan)

The live site runs as one web service plus a free PostgreSQL database and a free Key Value (Redis) instance, all in Frankfurt.

- `build.sh` installs requirements, collects static files, runs migrations, creates the groups, loads the seed data and creates the admin account from environment variables.
- `start.sh` starts the Celery worker with beat in the background and then Gunicorn in the foreground, so the whole app fits in the free web service.
- The service deploys automatically from the `main` branch.

Production environment variables are the same as above, plus `DATABASE_URL`, `CELERY_BROKER_URL` (Render's internal Key Value URL), `CLOUDINARY_URL`, `SITE_URL`, `PYTHON_VERSION`, `PYTHONUNBUFFERED=1` and the `DJANGO_SUPERUSER_*` values for the admin.

Notes about the free plan: the service sleeps after 15 minutes without visitors, and the worker and the daily archive job sleep with it. Uploaded photos are stored on Cloudinary because the server's disk is wiped on every deploy.

## Screenshots

![Home page](docs/screenshots/home.png)
![Post list](docs/screenshots/post-list.png)
![Match detail](docs/screenshots/match-detail.png)
![Moderation queue](docs/screenshots/moderation.png)
![API page](docs/screenshots/api.png)

## Project structure

```
config/        settings, urls, celery setup, test helpers
accounts/      custom user, profile, registration and login
locations/     areas
posts/         posts, categories, tags, reports, moderation pages
matches/       matches, alerts, scoring rules, Celery tasks, email notifications
messaging/     conversations and messages
api/           Django REST Framework serializers, permissions, views
templates/     base template, partials and page templates
static/        CSS and images
```