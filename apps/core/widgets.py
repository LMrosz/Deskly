from django import forms


class NativeDateInput(forms.DateInput):
    """Pole <input type="date">. Przeglądarka przyjmuje tylko format ISO,
    a nie polski dd.mm.rrrr – bez tego wartości początkowe były puste."""

    input_type = "date"

    def __init__(self, attrs=None):
        super().__init__(attrs=attrs, format="%Y-%m-%d")
