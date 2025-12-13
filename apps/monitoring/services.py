"""Monitoring syntetyczny usługi check-in (analiza, scenariusz 2 – dostępność)."""

import urllib.error
import urllib.request

from apps.core import clock

from .models import ServiceOutage


def is_service_up(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def record_probe_result(is_up):
    """Otwiera awarię przy pierwszej nieudanej próbie, zamyka przy pierwszej udanej."""
    ongoing = ServiceOutage.objects.filter(ended_at__isnull=True).first()
    if not is_up and ongoing is None:
        return ServiceOutage.objects.create(
            started_at=clock.now(), note="Wykryte automatycznie"
        )
    if is_up and ongoing is not None:
        ongoing.ended_at = clock.now()
        ongoing.save(update_fields=["ended_at"])
        return ongoing
    return None
