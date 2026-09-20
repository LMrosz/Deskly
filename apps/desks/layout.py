"""Plan strefy: stanowiska ze współrzędnymi stoją tam, gdzie ustawił je zarządca,
a pozostałe są dokładane automatyczną siatką pod nimi – plan działa od razu,
zanim ktokolwiek otworzy edytor."""

from dataclasses import dataclass, field
from itertools import count

from django.conf import settings
from django.utils.translation import gettext as _

CELL = 80  # jednostek SVG na kratkę siatki
DESK_LONG, DESK_SHORT = 64, 40  # blat w kratce


@dataclass(frozen=True)
class Placement:
    desk: object
    x: int
    y: int
    rotation: int = 0
    auto: bool = False

    @property
    def cx(self):
        return self.x * CELL + CELL // 2

    @property
    def cy(self):
        return self.y * CELL + CELL // 2

    @property
    def width(self):
        return DESK_SHORT if self.rotation == 90 else DESK_LONG

    @property
    def height(self):
        return DESK_LONG if self.rotation == 90 else DESK_SHORT

    @property
    def left(self):
        return self.cx - self.width // 2

    @property
    def top(self):
        return self.cy - self.height // 2


@dataclass
class Plan:
    placements: list = field(default_factory=list)
    columns: int = 0
    rows: int = 0

    @property
    def width(self):
        return self.columns * CELL

    @property
    def height(self):
        return self.rows * CELL

    @property
    def has_auto(self):
        return any(p.auto for p in self.placements)


def build_plan(desks, columns=None):
    columns = columns or settings.MAP_GRID_COLUMNS
    placements, waiting, taken = [], [], set()
    for desk in desks:
        cell = (desk.map_x, desk.map_y)
        if desk.has_map_position and cell not in taken:
            taken.add(cell)
            placements.append(Placement(desk, desk.map_x, desk.map_y, desk.map_rotation))
        else:
            waiting.append(desk)

    width = max([columns] + [p.x + 1 for p in placements])
    # Nieułożone stanowiska pod planem, z pustym wierszem odstępu.
    first_row = max((p.y for p in placements), default=-2) + 2
    cells = ((x, y) for y in count(first_row) for x in range(width))
    for desk, (x, y) in zip(waiting, cells):
        placements.append(Placement(desk, x, y, auto=True))

    rows = max((p.y for p in placements), default=0) + 1
    placements.sort(key=lambda p: (p.y, p.x))
    return Plan(placements, width, rows)


NO_ZONE = "none"


def plan_zone(selected):
    """Plan pokazuje jedną strefę; stanowiska bez strefy mają własny plan.
    Zwraca (wybrana wartość, opcje do listy, stanowiska strefy)."""
    from .models import Desk, Zone

    choices = [(str(zone.pk), zone.name) for zone in Zone.objects.all()]
    if Desk.objects.filter(zone=None).exists():
        choices.append((NO_ZONE, _("bez strefy")))
    if selected not in {value for value, label in choices}:
        selected = choices[0][0] if choices else NO_ZONE
    desks = Desk.objects.select_related("zone")
    desks = desks.filter(zone=None) if selected == NO_ZONE else desks.filter(zone_id=int(selected))
    return selected, choices, desks
