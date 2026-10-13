from django.utils.translation import gettext_lazy as _

# Nagłówki kolumn z wartościami cech.
FEATURE_NAMES = {
    "uses_since_repair": _("użycia od naprawy"),
    "uses_last_14_days": _("użycia w 14 dni"),
    "faults_last_90_days": _("usterki w 90 dni"),
    "days_since_fault": _("dni od usterki"),
}

# Główny powód ryzyka: cecha, która najbardziej podniosła wynik, i jej kierunek.
FEATURE_REASONS = {
    "uses_since_repair:high": _("dużo użyć od ostatniej naprawy"),
    "uses_since_repair:low": _("niedawno naprawiane"),
    "uses_last_14_days:high": _("intensywne użycie w ostatnich dniach"),
    "uses_last_14_days:low": _("mało używane w ostatnich dniach"),
    "faults_last_90_days:high": _("psuło się w ostatnich miesiącach"),
    "faults_last_90_days:low": _("nie psuło się w ostatnich miesiącach"),
    "days_since_fault:high": _("dawno nie było przeglądu ani usterki"),
    "days_since_fault:low": _("niedawno miało usterkę"),
    "none": _("brak wyraźnych sygnałów"),
}


PROFILE_FEATURE_NAMES = {
    "bookings_per_week": _("rezerwacji tygodniowo"),
    "no_show_rate": _("rezerwacje przepadłe bez obecności"),
    "late_cancel_rate": _("odwołania po terminie"),
    "lead_days": _("rezerwacja z wyprzedzeniem (dni)"),
    "monday_friday_share": _("rezerwacje na poniedziałek i piątek"),
    "arrival_hour": _("zwykła godzina przyjścia"),
    "zone_loyalty": _("rezerwacje w ulubionej strefie"),
    "team_day_share": _("rezerwacje w dni zespołowe"),
}
PERCENT_FEATURES = {"no_show_rate", "late_cancel_rate", "monday_friday_share", "zone_loyalty", "team_day_share"}


def format_feature(name, value):
    if value is None:
        return "—"
    if name in PERCENT_FEATURES:
        return f"{round(value * 100)}%"
    if name == "arrival_hour":
        hours, minutes = int(value), int(round((value % 1) * 60)) % 60
        return f"{hours}:{minutes:02d}"
    return f"{value:.1f}".replace(".", ",")
