from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy


class BookingError(Exception):
    """Rezerwacja nie może zostać utworzona; komunikat jest dla użytkownika."""

    message = gettext_lazy("Nie można utworzyć rezerwacji.")

    def __init__(self, message=None):
        super().__init__(message or self.message)


class DateOutsideHorizon(BookingError):
    pass


class DateInPast(BookingError):
    message = gettext_lazy("Nie można rezerwować na dzień, który już minął.")


class InvalidArrivalTime(BookingError):
    message = gettext_lazy("Wybierz godzinę przyjścia z listy dostępnych godzin.")


class DeskOutOfOrder(BookingError):
    message = gettext_lazy("To stanowisko jest niedostępne z powodu usterki.")


class ConfirmationDeadlinePassed(BookingError):
    message = gettext_lazy(
        "Termin potwierdzenia dla tej godziny przyjścia już minął. Wybierz późniejszą godzinę."
    )


class UserAlreadyHasReservation(BookingError):
    """RB-01. Przechowuje istniejącą rezerwację, żeby zaproponować zamianę."""

    def __init__(self, existing):
        self.existing = existing
        super().__init__(
            _(
                "Masz już rezerwację stanowiska %(desk)s na ten dzień. "
                "Możesz zamienić stanowisko."
            )
            % {"desk": existing.desk}
        )


class DeskAlreadyTaken(BookingError):
    message = gettext_lazy(
        "To stanowisko zostało właśnie zajęte. Wybierz inne z listy wolnych."
    )


class ReservationNotChangeable(BookingError):
    message = gettext_lazy("Tej rezerwacji nie można już zmienić.")


class CheckInError(Exception):
    """Nie można potwierdzić obecności; komunikat jest dla użytkownika."""

    message = gettext_lazy("Nie można potwierdzić obecności.")

    def __init__(self, message=None):
        super().__init__(message or self.message)


class NoReservationToday(CheckInError):
    message = gettext_lazy("Nie masz dziś rezerwacji stanowiska.")


class CheckInWrongDay(CheckInError):
    def __init__(self, reservation):
        self.reservation = reservation
        super().__init__(
            _("Check-in jest możliwy tylko w dniu rezerwacji (%(date)s).")
            % {"date": f"{reservation.date:%d.%m.%Y}"}
        )


class CheckInTooEarly(CheckInError):
    def __init__(self, opens_at):
        super().__init__(
            _("Check-in będzie możliwy od %(time)s.") % {"time": f"{opens_at:%H:%M}"}
        )


class CheckInTooLate(CheckInError):
    """Termin potwierdzenia minął – rezerwacja jest (lub zaraz będzie) zwolniona."""

    def __init__(self, reservation):
        from django.utils import timezone

        self.reservation = reservation
        deadline = timezone.localtime(reservation.confirmation_deadline)
        super().__init__(
            _(
                "Twoja rezerwacja stanowiska %(desk)s została zwolniona o %(time)s, "
                "bo nie potwierdzono obecności. Wybierz wolne stanowisko."
            )
            % {"desk": reservation.desk, "time": f"{deadline:%H:%M}"}
        )


class WrongDeskScanned(CheckInError):
    """Zeskanowano inne stanowisko niż zarezerwowane – można zaproponować przeniesienie."""

    def __init__(self, reservation, scanned_desk):
        self.reservation = reservation
        self.scanned_desk = scanned_desk
        super().__init__(
            _("Twoja rezerwacja dotyczy stanowiska %(mine)s, a zeskanowano %(scanned)s.")
            % {"mine": reservation.desk, "scanned": scanned_desk}
        )


class AlreadyCheckedIn(CheckInError):
    def __init__(self, reservation):
        from django.utils import timezone

        self.reservation = reservation
        checked_in_at = timezone.localtime(reservation.checked_in_at)
        super().__init__(
            _("Obecność przy stanowisku %(desk)s potwierdzono już o %(time)s.")
            % {"desk": reservation.desk, "time": f"{checked_in_at:%H:%M}"}
        )


class CheckOutError(Exception):
    message = gettext_lazy(
        "Stanowisko można zwolnić tylko w dniu rezerwacji, po potwierdzeniu obecności."
    )

    def __init__(self, message=None):
        super().__init__(message or self.message)


class CancellationError(Exception):
    message = gettext_lazy("Nie można anulować rezerwacji.")

    def __init__(self, message=None):
        super().__init__(message or self.message)


class CancellationTooLate(CancellationError):
    message = gettext_lazy(
        "Termin potwierdzenia minął – rezerwacja została lub zaraz zostanie "
        "zwolniona automatycznie."
    )


class ReservationNotCancellable(CancellationError):
    message = gettext_lazy("Tej rezerwacji nie można już anulować.")
