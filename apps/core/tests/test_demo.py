import pytest
from django.core.management import CommandError, call_command

from apps.accounts.models import User
from apps.core.demo import DemoConfig, seed_demo
from apps.desks.models import Desk, Zone

SMALL = dict(desks=10, users=14, zones=2, history_days=10, upcoming_days=3)


@pytest.fixture
def seeded(db, set_now):
    set_now(2026, 12, 2, 12, 0)
    return seed_demo(DemoConfig(**SMALL))


def test_creates_desks_in_zones_and_users(seeded):
    assert Zone.objects.count() == 2
    assert Desk.objects.count() == 10
    assert set(Desk.objects.values_list("code", flat=True)) >= {"A-01", "B-05"}
    assert User.objects.filter(role=User.Role.OFFICE_MANAGER).count() == 1
    assert User.objects.filter(role=User.Role.MANAGEMENT).count() == 1
    assert User.objects.get(username="demo-p001").check_password("deskly-demo")


def test_refuses_to_seed_twice(seeded):
    with pytest.raises(CommandError, match="pustej bazy"):
        call_command("seed_demo", desks=5, users=5)
