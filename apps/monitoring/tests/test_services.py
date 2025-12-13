import pytest

from apps.monitoring.models import ServiceOutage
from apps.monitoring.services import is_service_up, record_probe_result


@pytest.mark.django_db
def test_failed_probe_opens_outage(set_now):
    moment = set_now(2026, 11, 17, 9, 50)

    outage = record_probe_result(is_up=False)

    assert outage.started_at == moment
    assert outage.is_ongoing


@pytest.mark.django_db
def test_next_failed_probes_keep_single_outage(set_now):
    set_now(2026, 11, 17, 9, 50)
    record_probe_result(is_up=False)
    set_now(2026, 11, 17, 9, 51)
    record_probe_result(is_up=False)

    assert ServiceOutage.objects.count() == 1


@pytest.mark.django_db
def test_successful_probe_closes_outage(set_now):
    set_now(2026, 11, 17, 9, 50)
    record_probe_result(is_up=False)
    moment = set_now(2026, 11, 17, 10, 10)

    outage = record_probe_result(is_up=True)

    assert outage.ended_at == moment


@pytest.mark.django_db
def test_successful_probe_without_outage_changes_nothing():
    assert record_probe_result(is_up=True) is None
    assert ServiceOutage.objects.count() == 0


def test_unreachable_service_is_down():
    assert not is_service_up("http://127.0.0.1:9/health/", timeout=1)


@pytest.mark.django_db
def test_probe_task_opens_outage_when_service_is_down(settings, set_now):
    from apps.monitoring.tasks import probe_check_in_availability

    settings.CHECK_IN_HEALTH_URL = "http://127.0.0.1:9/health/"
    set_now(2026, 11, 17, 9, 50)

    assert probe_check_in_availability.delay().get() is False
    assert ServiceOutage.objects.filter(ended_at__isnull=True).exists()
