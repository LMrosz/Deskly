import pytest
from django.core import mail
from django.utils import timezone

from apps.maintenance.services import report_fault
from apps.reservations.tests.factories import make_desk, make_user


@pytest.mark.django_db
def test_office_managers_are_emailed_about_new_fault(
    office_manager, django_capture_on_commit_callbacks
):
    office_manager.email = "zarzadca@example.com"
    office_manager.save()
    make_user("p2", email="pracownik@example.com")

    with django_capture_on_commit_callbacks(execute=True):
        report_fault(make_user("p1"), make_desk("B-12"), "Monitor nie działa")

    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["zarzadca@example.com"]
    assert "B-12" in mail.outbox[0].subject
    assert "Monitor nie działa" in mail.outbox[0].body


@pytest.mark.django_db
def test_ordering_repair_records_time(set_now):
    from apps.maintenance.exceptions import RepairAlreadyOrdered
    from apps.maintenance.models import FaultReport
    from apps.maintenance.services import order_repair

    report = FaultReport.objects.create(
        desk=make_desk(), reported_by=make_user(), description="Monitor"
    )
    set_now(2026, 11, 17, 11, 0)

    report = order_repair(report)

    assert report.status == FaultReport.Status.REPAIR_ORDERED
    assert f"{timezone.localtime(report.repair_ordered_at):%H:%M}" == "11:00"
    with pytest.raises(RepairAlreadyOrdered):
        order_repair(report)


@pytest.mark.django_db
def test_taking_desk_out_of_order_cancels_its_reservations(set_now):
    from apps.desks.models import Desk
    from apps.maintenance.services import take_desk_out_of_order
    from apps.reservations.models import Reservation
    from apps.reservations.tests.factories import make_reservation

    reservation = make_reservation()
    set_now(2026, 11, 17, 8, 0)

    cancelled = take_desk_out_of_order(reservation.desk)

    reservation.refresh_from_db()
    assert cancelled == [reservation]
    assert reservation.status == Reservation.Status.CANCELLED_DESK_FAULT
    assert Desk.objects.get().status == Desk.Status.OUT_OF_ORDER
