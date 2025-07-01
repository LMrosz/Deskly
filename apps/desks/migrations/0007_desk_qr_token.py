import uuid

from django.db import migrations, models


def generate_qr_tokens(apps, schema_editor):
    Desk = apps.get_model("desks", "Desk")
    for desk in Desk.objects.filter(qr_token__isnull=True).iterator():
        desk.qr_token = uuid.uuid4()
        desk.save(update_fields=["qr_token"])


class Migration(migrations.Migration):
    dependencies = [
        ("desks", "0006_desk_description"),
    ]

    operations = [
        migrations.AddField(
            model_name="desk",
            name="qr_token",
            field=models.UUIDField(null=True, editable=False),
        ),
        migrations.RunPython(generate_qr_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="desk",
            name="qr_token",
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                help_text="Zakodowany w naklejce QR na stanowisku; potwierdza obecność.",
                unique=True,
                verbose_name="token kodu QR",
            ),
        ),
    ]
