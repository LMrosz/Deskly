from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Desk

MAX_CELL = 99
ROTATIONS = [(0, "0°"), (90, "90°")]


class LayoutForm(forms.Form):
    """Pozycje wszystkich stanowisk strefy naraz. Puste kolumna i wiersz
    oznaczają „ułóż automatycznie”."""

    def __init__(self, placements, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.placements = placements
        for p in placements:
            pk = p.desk.pk
            self.fields[f"x-{pk}"] = forms.IntegerField(
                label=_("kolumna"), min_value=0, max_value=MAX_CELL, required=False, initial=p.x
            )
            self.fields[f"y-{pk}"] = forms.IntegerField(
                label=_("wiersz"), min_value=0, max_value=MAX_CELL, required=False, initial=p.y
            )
            self.fields[f"r-{pk}"] = forms.TypedChoiceField(
                label=_("obrót"), choices=ROTATIONS, coerce=int, initial=p.rotation
            )

    def rows(self):
        return [
            {
                "placement": p,
                "x": self[f"x-{p.desk.pk}"],
                "y": self[f"y-{p.desk.pk}"],
                "rotation": self[f"r-{p.desk.pk}"],
            }
            for p in self.placements
        ]

    def clean(self):
        data = super().clean()
        cells = {}
        for p in self.placements:
            pk = p.desk.pk
            x, y = data.get(f"x-{pk}"), data.get(f"y-{pk}")
            if (x is None) != (y is None):
                self.add_error(f"x-{pk}", _("Podaj kolumnę i wiersz albo zostaw oba puste."))
            elif x is not None:
                cells.setdefault((x, y), []).append(p.desk.code)
        clashes = [", ".join(codes) for codes in cells.values() if len(codes) > 1]
        if clashes:
            raise forms.ValidationError(
                _("Kilka stanowisk w tej samej kratce: %(desks)s.") % {"desks": "; ".join(clashes)}
            )
        return data

    def save(self):
        desks = []
        for p in self.placements:
            desk, pk = p.desk, p.desk.pk
            desk.map_x = self.cleaned_data[f"x-{pk}"]
            desk.map_y = self.cleaned_data[f"y-{pk}"]
            desk.map_rotation = self.cleaned_data[f"r-{pk}"]
            desks.append(desk)
        Desk.objects.bulk_update(desks, ["map_x", "map_y", "map_rotation"])
