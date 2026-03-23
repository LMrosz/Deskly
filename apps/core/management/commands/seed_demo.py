from django.core.management.base import BaseCommand, CommandError

from apps.core.demo import DemoConfig, DemoDataExists, seed_demo


class Command(BaseCommand):
    help = "Wgrywa dane demonstracyjne (stanowiska, pracownicy, historia rezerwacji)."

    def add_arguments(self, parser):
        defaults = DemoConfig()
        parser.add_argument("--desks", type=int, default=defaults.desks)
        parser.add_argument("--users", type=int, default=defaults.users)
        parser.add_argument("--zones", type=int, default=defaults.zones)
        parser.add_argument("--history-days", type=int, default=defaults.history_days)
        parser.add_argument("--upcoming-days", type=int, default=defaults.upcoming_days)
        parser.add_argument("--seed", type=int, default=defaults.seed)
        parser.add_argument("--password", default=defaults.password)

    def handle(self, *args, **options):
        config = DemoConfig(
            desks=options["desks"],
            users=options["users"],
            zones=options["zones"],
            history_days=options["history_days"],
            upcoming_days=options["upcoming_days"],
            seed=options["seed"],
            password=options["password"],
        )
        try:
            summary = seed_demo(config)
        except DemoDataExists as error:
            raise CommandError(str(error))
        for name, count in summary.items():
            self.stdout.write(f"{name}: {count}")
        self.stdout.write(self.style.SUCCESS("Dane demonstracyjne gotowe."))
