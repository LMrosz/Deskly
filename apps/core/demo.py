"""Dane demonstracyjne: biuro z historią rezerwacji, usterkami i zespołami.

Wszystkie liczby pochodzą z DemoConfig – przykład z analizy (80 biurek,
120 osób) to tylko wartości domyślne.
"""

import random
from dataclasses import dataclass

from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.accounts.models import User
from apps.desks.models import Desk, Zone

FIRST_NAMES = ["Kasia", "Tomek", "Ania", "Piotr", "Ola", "Marek", "Ewa", "Kuba", "Magda", "Paweł"]
LAST_NAMES = ["Nowak", "Kowalski", "Wiśniewska", "Wójcik", "Kamińska", "Lewandowski", "Zając"]


@dataclass
class DemoConfig:
    desks: int = 80
    users: int = 120
    zones: int = 4
    history_days: int = 60
    upcoming_days: int = 7
    seed: int = 2026
    password: str = "deskly-demo"


class DemoDataExists(Exception):
    pass


def seed_demo(config):
    """Tworzy dane demonstracyjne w pustej bazie i zwraca podsumowanie liczb."""
    if Desk.objects.exists() or User.objects.filter(username__startswith="demo-").exists():
        raise DemoDataExists("Baza zawiera już stanowiska – dane demo wgrywamy do pustej bazy.")
    rng = random.Random(config.seed)
    with transaction.atomic():
        desks = _create_desks(config)
        users = _create_users(config, rng)
    return {"stanowiska": len(desks), "pracownicy": len(users)}


def _create_desks(config):
    zones = Zone.objects.bulk_create(
        Zone(name=f"Piętro {number}") for number in range(1, config.zones + 1)
    )
    per_zone = -(-config.desks // len(zones))  # zaokrąglenie w górę
    desks = []
    for index in range(config.desks):
        zone = zones[index // per_zone]
        desks.append(
            Desk(
                code=f"{chr(ord('A') + zones.index(zone))}-{index % per_zone + 1:02d}",
                zone=zone,
                description=("Monitor 27\", stacja dokująca" if index % 3 else "Strefa cicha"),
            )
        )
    return Desk.objects.bulk_create(desks)


def _create_users(config, rng):
    password = make_password(config.password)  # jeden hash zamiast setek
    staff = [
        User(username="demo-admin", is_staff=True, is_superuser=True, first_name="Admin"),
        User(username="demo-zarzadca", role=User.Role.OFFICE_MANAGER, first_name="Mateusz"),
        User(username="demo-zarzad", role=User.Role.MANAGEMENT, first_name="Zarząd"),
    ]
    employees = [
        User(
            username=f"demo-p{number:03d}",
            first_name=rng.choice(FIRST_NAMES),
            last_name=rng.choice(LAST_NAMES),
        )
        for number in range(1, config.users + 1)
    ]
    for user in staff + employees:
        user.password = password
        user.email = f"{user.username}@example.com"
    User.objects.bulk_create(staff)
    return User.objects.bulk_create(employees)
