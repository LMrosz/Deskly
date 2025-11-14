"""Aplikacja Celery: zadania w tle i harmonogram (Celery Beat)."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("deskly")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
