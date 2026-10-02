from django.utils.translation import gettext_lazy as _

# Nagłówki kolumn z wartościami cech.
FEATURE_NAMES = {
    "uses_since_repair": _("użycia od naprawy"),
    "uses_last_14_days": _("użycia w 14 dni"),
    "faults_last_90_days": _("usterki w 90 dni"),
    "days_since_fault": _("dni od usterki"),
}

# Główny powód wysokiego ryzyka – cecha, która najbardziej podniosła wynik.
FEATURE_REASONS = {
    "uses_since_repair": _("dużo użyć od ostatniej naprawy"),
    "uses_last_14_days": _("intensywne użycie w ostatnich dniach"),
    "faults_last_90_days": _("psuło się w ostatnich miesiącach"),
    "days_since_fault": _("dawno nie było przeglądu ani usterki"),
}
