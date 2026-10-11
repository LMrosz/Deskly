"""Nazwy grup pracowników nadawane na podstawie środków grup.

Środki są w przestrzeni cech ustandaryzowanych (z-score), więc „wysoko” znaczy
„wyraźnie powyżej średniej w biurze”, niezależnie od jednostek.
"""

import numpy as np
from django.utils.translation import gettext_lazy as _

from .profiling_features import PROFILE_FEATURES

# (klucz, cecha, kierunek) w kolejności ważności – każda grupa dostaje jedną nazwę.
CRITERIA = [
    ("books_ahead", "no_show_rate", 1),
    ("regular", "bookings_per_week", 1),
    ("occasional", "bookings_per_week", -1),
    ("early_bird", "arrival_hour", -1),
    ("team_player", "team_day_share", 1),
]
BALANCED = "balanced"
# Środek grupy musi odstawać od średniej co najmniej o tyle odchyleń.
DISTINCT = 0.3

SEGMENTS = {
    "books_ahead": {
        "name": _("Rezerwuje na zapas"),
        "description": _("Część rezerwacji przepada bez odwołania – miejsce stoi puste, choć mógłby z niego skorzystać ktoś inny."),
    },
    "regular": {
        "name": _("Stały bywalec"),
        "description": _("Przychodzi do biura często i zwykle wykorzystuje rezerwacje."),
    },
    "occasional": {
        "name": _("Okazjonalny gość"),
        "description": _("Bywa w biurze rzadko, na konkretne okazje."),
    },
    "early_bird": {
        "name": _("Ranny ptaszek"),
        "description": _("Przychodzi wcześniej niż większość biura."),
    },
    "team_player": {
        "name": _("Gracz zespołowy"),
        "description": _("Przychodzi głównie w dni zespołowe."),
    },
    BALANCED: {
        "name": _("Zrównoważony"),
        "description": _("Nawyki bliskie średniej w biurze."),
    },
}


def name_segments(centroids):
    """Lista kluczy z SEGMENTS, po jednym na środek grupy."""
    names = [None] * len(centroids)
    for key, feature, direction in CRITERIA:
        column = PROFILE_FEATURES.index(feature)
        candidates = [i for i, name in enumerate(names) if name is None]
        if not candidates:
            break
        best = max(candidates, key=lambda i: direction * centroids[i][column])
        if direction * centroids[best][column] >= DISTINCT:
            names[best] = key
    return [name or BALANCED for name in names]
