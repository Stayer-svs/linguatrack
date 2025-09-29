web: gunicorn config.wsgi:application
worker: celery -A config.celery worker --loglevel=info
beat: celery -A config.celery beat --loglevel=info
