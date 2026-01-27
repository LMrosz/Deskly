import pytest

from apps.maintenance.models import FaultReport
from apps.reservations.tests.factories import make_desk, make_user


@pytest.mark.django_db
def test_new_report_is_open_and_timestamped(set_now):
    set_now(2026, 11, 17, 9, 15)

    report = FaultReport.objects.create(
        desk=make_desk(), reported_by=make_user(), description="Monitor nie działa"
    )

    assert report.status == FaultReport.Status.NEW
    assert report.is_open
    assert f"{report.reported_at:%Y-%m-%d}" == "2026-11-17"
    assert str(report) == "B-12 – nowe"
