class BookingError(Exception):
    """Rezerwacja nie może zostać utworzona; komunikat jest dla użytkownika."""

    message = "Nie można utworzyć rezerwacji."

    def __init__(self, message=None):
        super().__init__(message or self.message)


class DateOutsideHorizon(BookingError):
    pass


class DateInPast(BookingError):
    message = "Nie można rezerwować na dzień, który już minął."


class InvalidArrivalTime(BookingError):
    message = "Wybierz godzinę przyjścia z listy dostępnych godzin."


class DeskOutOfOrder(BookingError):
    message = "To stanowisko jest niedostępne z powodu usterki."


class ConfirmationDeadlinePassed(BookingError):
    message = "Termin potwierdzenia dla tej godziny przyjścia już minął. Wybierz późniejszą godzinę."


class UserAlreadyHasReservation(BookingError):
    """RB-01. Przechowuje istniejącą rezerwację, żeby zaproponować zamianę."""

    def __init__(self, existing):
        self.existing = existing
        super().__init__(
            f"Masz już rezerwację stanowiska {existing.desk} na ten dzień. "
            "Możesz zamienić stanowisko."
        )


class DeskAlreadyTaken(BookingError):
    message = "To stanowisko zostało właśnie zajęte. Wybierz inne z listy wolnych."


class ReservationNotChangeable(BookingError):
    message = "Tej rezerwacji nie można już zmienić."


class CheckInError(Exception):
    """Nie można potwierdzić obecności; komunikat jest dla użytkownika."""

    message = "Nie można potwierdzić obecności."

    def __init__(self, message=None):
        super().__init__(message or self.message)


class NoReservationToday(CheckInError):
    message = "Nie masz dziś rezerwacji stanowiska."


class CheckInWrongDay(CheckInError):
    def __init__(self, reservation):
        self.reservation = reservation
        super().__init__(
            "Check-in jest możliwy tylko w dniu rezerwacji "
            f"({reservation.date:%d.%m.%Y})."
        )


class CheckInTooEarly(CheckInError):
    def __init__(self, opens_at):
        super().__init__(f"Check-in będzie możliwy od {opens_at:%H:%M}.")


class CheckInTooLate(CheckInError):
    """Termin potwierdzenia minął – rezerwacja jest (lub zaraz będzie) zwolniona."""

    def __init__(self, reservation):
        from django.utils import timezone

        self.reservation = reservation
        deadline = timezone.localtime(reservation.confirmation_deadline)
        super().__init__(
            f"Twoja rezerwacja stanowiska {reservation.desk} została zwolniona "
            f"o {deadline:%H:%M}, bo nie potwierdzono obecności. "
            "Wybierz wolne stanowisko."
        )


class WrongDeskScanned(CheckInError):
    """Zeskanowano inne stanowisko niż zarezerwowane – można zaproponować przeniesienie."""

    def __init__(self, reservation, scanned_desk):
        self.reservation = reservation
        self.scanned_desk = scanned_desk
        super().__init__(
            f"Twoja rezerwacja dotyczy stanowiska {reservation.desk}, "
            f"a zeskanowano {scanned_desk}."
        )


class AlreadyCheckedIn(CheckInError):
    def __init__(self, reservation):
        from django.utils import timezone

        self.reservation = reservation
        super().__init__(
            f"Obecność przy stanowisku {reservation.desk} potwierdzono już o "
            f"{timezone.localtime(reservation.checked_in_at):%H:%M}."
        )


class CancellationError(Exception):
    message = "Nie można anulować rezerwacji."

    def __init__(self, message=None):
        super().__init__(message or self.message)


class CancellationTooLate(CancellationError):
    message = (
        "Termin potwierdzenia minął – rezerwacja została lub zaraz zostanie "
        "zwolniona automatycznie."
    )


class ReservationNotCancellable(CancellationError):
    message = "Tej rezerwacji nie można już anulować."
