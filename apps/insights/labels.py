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
