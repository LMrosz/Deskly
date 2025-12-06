from django.core.management.base import BaseCommand

from apps.reservations.services import process_deadlines


class Command(BaseCommand):
    help = (
        "Przesuwa terminy po awarii (RB-09) i zwalnia rezerwacje bez check-in "
        "po terminie potwierdzenia (RB-05)."
    )

    def handle(self, *args, **options):
        postponed, released = process_deadlines()
        self.stdout.write(f"Przesunięto terminów: {len(postponed)}")
        self.stdout.write(f"Zwolniono rezerwacji: {len(released)}")
