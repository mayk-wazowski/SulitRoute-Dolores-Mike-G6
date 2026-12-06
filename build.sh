#!/usr/bin/env bash
# Render build command: install packages, collect static files, apply migrations, load demo data.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Test accounts and sample store prices (both commands are safe to run on every deploy).
python manage.py seed_demo
python manage.py load_sample_stores
