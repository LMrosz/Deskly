class TeamDayError(Exception):
    message = "Nie można zaplanować dnia zespołowego."

    def __str__(self):
        return self.message


class TeamDayInPast(TeamDayError):
    message = "Dnia zespołowego nie można zaplanować wstecz."


class TeamDayOnWeekend(TeamDayError):
    message = "Dzień zespołowy musi przypadać w dzień roboczy."


class TeamDayAlreadyPlanned(TeamDayError):
    message = "Ten dzień jest już zaplanowany dla zespołu."
