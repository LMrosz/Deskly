from django.utils.translation import gettext_lazy as _


class TeamDayError(Exception):
    message = _("Nie można zaplanować dnia zespołowego.")

    def __str__(self):
        return str(self.message)


class TeamDayInPast(TeamDayError):
    message = _("Dnia zespołowego nie można zaplanować wstecz.")


class TeamDayOnWeekend(TeamDayError):
    message = _("Dzień zespołowy musi przypadać w dzień roboczy.")


class TeamDayAlreadyPast(TeamDayError):
    message = _("Dzień zespołowy już minął – nie można go odwołać.")


class TeamDayAlreadyPlanned(TeamDayError):
    message = _("Ten dzień jest już zaplanowany dla zespołu.")
