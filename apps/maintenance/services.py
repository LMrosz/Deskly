"""Obsługa zgłoszeń usterek stanowisk."""

from django.db import transaction

from .models import FaultReport


def report_fault(user, desk, description):
    from apps.notifications.tasks import send_fault_reported

    report = FaultReport.objects.create(
        desk=desk, reported_by=user, description=description.strip()
    )
    transaction.on_commit(lambda: send_fault_reported.delay(report.pk))
    return report
