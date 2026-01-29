import pytest
from django.core import mail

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
