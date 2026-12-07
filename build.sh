#!/usr/bin/env bash

set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py setup_groups
python manage.py seed_data
python manage.py createsuperuser --no-input || true