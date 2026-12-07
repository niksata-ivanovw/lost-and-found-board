#!/usr/bin/env bash

set -o errexit

celery -A config worker --beat --pool=solo --loglevel=info &

exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 4