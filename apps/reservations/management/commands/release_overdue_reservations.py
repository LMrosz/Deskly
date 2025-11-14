from django.core.management.base import BaseCommand

from apps.reservations.services import release_overdue_reservations


class Command(BaseCommand):
    help = "Zwalnia rezerwacje bez check-in po terminie potwierdzenia (RB-05)."

    def handle(self, *args, **options):
        released = release_overdue_reservations()
        self.stdout.write(f"Zwolniono rezerwacji: {len(released)}")
