from django.utils.translation import gettext_lazy as _


class MaintenanceError(Exception):
    message = _("Nie można wykonać tej operacji na zgłoszeniu.")

    def __str__(self):
        return str(self.message)


class RepairAlreadyOrdered(MaintenanceError):
    message = _("Naprawa tej usterki została już zlecona.")


class ReportAlreadyResolved(MaintenanceError):
    message = _("To zgłoszenie jest już zamknięte.")
