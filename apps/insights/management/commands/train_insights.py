from django.core.management.base import BaseCommand

from apps.insights.training import train_all


class Command(BaseCommand):
    help = "Trenuje modele AI na historii z bazy (normalnie robi to zadanie nocne)."

    def handle(self, *args, **options):
        for name, result in train_all().items():
            self.stdout.write(f"{name}: {result}")
