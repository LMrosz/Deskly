"""Obsługa zgłoszeń usterek stanowisk."""

from django.db import transaction

from apps.core import clock
from apps.desks.models import Desk
from apps.reservations.services import cancel_for_desk_fault

from .exceptions import RepairAlreadyOrdered, ReportAlreadyResolved
from .models import FaultReport


def report_fault(user, desk, description):
    from apps.notifications.tasks import send_fault_reported

    report = FaultReport.objects.create(
        desk=desk, reported_by=user, description=description.strip()
    )
    transaction.on_commit(lambda: send_fault_reported.delay(report.pk))
    return report


def order_repair(report):
    """Zarządca zleca naprawę; czas od zgłoszenia do zlecenia to miara KPI."""
    with transaction.atomic():
        report = FaultReport.objects.select_for_update().get(pk=report.pk)
        if report.status == FaultReport.Status.RESOLVED:
            raise ReportAlreadyResolved
        if report.status == FaultReport.Status.REPAIR_ORDERED:
            raise RepairAlreadyOrdered
        report.status = FaultReport.Status.REPAIR_ORDERED
        report.repair_ordered_at = clock.now()
        report.save(update_fields=["status", "repair_ordered_at"])
    return report


def take_desk_out_of_order(desk):
    """Wyłącza stanowisko z rezerwacji i anuluje jego aktywne rezerwacje."""
    with transaction.atomic():
        Desk.objects.filter(pk=desk.pk).update(status=Desk.Status.OUT_OF_ORDER)
        desk.status = Desk.Status.OUT_OF_ORDER
        cancelled = cancel_for_desk_fault(desk)
        transaction.on_commit(lambda: _notify_cancelled(cancelled))
    return cancelled


def _notify_cancelled(reservations):
    from apps.notifications.tasks import send_desk_fault_cancelled

    for reservation in reservations:
        send_desk_fault_cancelled.delay(reservation.pk)


def return_desk_to_service(desk):
    """Przywraca stanowisko do rezerwacji; otwarte zgłoszenia zostają otwarte."""
    Desk.objects.filter(pk=desk.pk).update(status=Desk.Status.OPERATIONAL)
    desk.status = Desk.Status.OPERATIONAL
    return desk


def open_reports_count(desk_id):
    return FaultReport.objects.filter(desk_id=desk_id, status__in=FaultReport.OPEN_STATUSES).count()


def resolve_fault(report):
    """Zamyka zgłoszenie; stanowisko wraca, gdy nie ma innych otwartych usterek."""
    with transaction.atomic():
        report = FaultReport.objects.select_for_update().get(pk=report.pk)
        if report.status == FaultReport.Status.RESOLVED:
            raise ReportAlreadyResolved
        now = clock.now()
        report.status = FaultReport.Status.RESOLVED
        report.resolved_at = now
        if report.repair_ordered_at is None:
            report.repair_ordered_at = now
        report.save(update_fields=["status", "resolved_at", "repair_ordered_at"])

        still_faulty = FaultReport.objects.filter(
            desk_id=report.desk_id, status__in=FaultReport.OPEN_STATUSES
        ).exists()
        if not still_faulty:
            Desk.objects.filter(pk=report.desk_id).update(status=Desk.Status.OPERATIONAL)
    return report
