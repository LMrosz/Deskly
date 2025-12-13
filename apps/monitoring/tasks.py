from celery import shared_task
from django.conf import settings

from .services import is_service_up, record_probe_result


@shared_task
def probe_check_in_availability():
    is_up = is_service_up(settings.CHECK_IN_HEALTH_URL)
    record_probe_result(is_up)
    return is_up
