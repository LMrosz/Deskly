import datetime

from django.conf import settings
from django.db import migrations, models
from django.utils import timezone


def fill_deadlines(apps, schema_editor):
    Reservation = apps.get_model("reservations", "Reservation")
    grace = datetime.timedelta(minutes=settings.GRACE_PERIOD_MINUTES)
    for reservation in Reservation.objects.filter(confirmation_deadline__isnull=True).iterator():
        arrival = timezone.make_aware(
            datetime.datetime.combine(reservation.date, reservation.arrival_time)
        )
        reservation.confirmation_deadline = arrival + grace
        reservation.save(update_fields=["confirmation_deadline"])


class Migration(migrations.Migration):
    dependencies = [
        ("reservations", "0007_reservation_checked_in_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="reservation",
            name="confirmation_deadline",
            field=models.DateTimeField(null=True),
        ),
        migrations.RunPython(fill_deadlines, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="reservation",
            name="confirmation_deadline",
            field=models.DateTimeField(verbose_name="termin potwierdzenia"),
        ),
        migrations.AddIndex(
            model_name="reservation",
            index=models.Index(
                fields=["status", "confirmation_deadline"],
                name="reservation_deadline_idx",
            ),
        ),
    ]
