class BookingError(Exception):
    """Rezerwacja nie może zostać utworzona; komunikat jest dla użytkownika."""

    message = "Nie można utworzyć rezerwacji."

    def __init__(self, message=None):
        super().__init__(message or self.message)


class DateOutsideHorizon(BookingError):
    pass
