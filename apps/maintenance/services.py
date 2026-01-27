"""Obsługa zgłoszeń usterek stanowisk."""

from .models import FaultReport


def report_fault(user, desk, description):
    return FaultReport.objects.create(
        desk=desk, reported_by=user, description=description.strip()
    )
