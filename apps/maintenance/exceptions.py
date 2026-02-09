class MaintenanceError(Exception):
    message = "Nie można wykonać tej operacji na zgłoszeniu."

    def __str__(self):
        return self.message


class RepairAlreadyOrdered(MaintenanceError):
    message = "Naprawa tej usterki została już zlecona."


class ReportAlreadyResolved(MaintenanceError):
    message = "To zgłoszenie jest już zamknięte."
