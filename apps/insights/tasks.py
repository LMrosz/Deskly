from celery import shared_task

from .training import train_all


@shared_task
def train_insight_models():
    return train_all()
