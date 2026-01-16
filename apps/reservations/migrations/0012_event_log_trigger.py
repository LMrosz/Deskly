"""RB-08 na poziomie bazy: w PostgreSQL wyzwalacz blokuje UPDATE i DELETE
w ewidencji zdarzeń, także z pominięciem Django (np. z konsoli SQL)."""

from django.db import migrations

CREATE = """
CREATE OR REPLACE FUNCTION deskly_event_log_is_append_only() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'Ewidencja zdarzeń (RB-08) nie pozwala na zmianę ani usunięcie zapisu';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER reservation_event_append_only
BEFORE UPDATE OR DELETE ON reservations_reservationevent
FOR EACH ROW EXECUTE FUNCTION deskly_event_log_is_append_only();
"""

DROP = """
DROP TRIGGER IF EXISTS reservation_event_append_only ON reservations_reservationevent;
DROP FUNCTION IF EXISTS deskly_event_log_is_append_only();
"""


def create_trigger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(CREATE)


def drop_trigger(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DROP)


class Migration(migrations.Migration):
    dependencies = [
        ("reservations", "0011_reservation_event"),
    ]

    operations = [
        migrations.RunPython(create_trigger, drop_trigger),
    ]
