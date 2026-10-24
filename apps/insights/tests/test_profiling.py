import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.demo import DemoConfig, seed_demo
from apps.insights.exceptions import NotEnoughData
from apps.insights.models import EmployeeProfile, TrainedModel
from apps.insights.profiling import build_profiles
from apps.insights.segments import SEGMENTS
from apps.insights.training import train_all


@pytest.fixture
def office(db, set_now, settings):
    settings.PROFILING_HISTORY_DAYS = 120
    set_now(2026, 12, 2, 3, 0)
    seed_demo(DemoConfig(desks=60, users=80, zones=2, history_days=120, upcoming_days=3))


def test_nightly_training_builds_profiles_with_risk(office):
    results = train_all()

    assert isinstance(results["profiles"], dict)
    profiles = EmployeeProfile.objects.all()
    assert profiles.count() > 50
    assert {p.segment for p in profiles} <= set(SEGMENTS)
    assert all(0 < p.no_show_risk < 1 for p in profiles)
    summary = TrainedModel.objects.get(kind=TrainedModel.Kind.SEGMENTS).metrics
    assert sum(group["count"] for group in summary.values()) == profiles.count()


def test_people_who_object_lose_their_profile(office):
    from apps.accounts.models import User

    build_profiles()
    person = EmployeeProfile.objects.first().user
    User.objects.filter(pk=person.pk).update(profiling_objected_at=timezone.now())

    build_profiles()

    assert not EmployeeProfile.objects.filter(user=person).exists()


def test_disabling_profiling_removes_everything(office, settings):
    build_profiles()
    settings.PROFILING_ENABLED = False

    with pytest.raises(NotEnoughData):
        build_profiles()
    assert not EmployeeProfile.objects.exists()
    assert not TrainedModel.objects.filter(kind=TrainedModel.Kind.SEGMENTS).exists()


@pytest.mark.django_db
def test_deactivated_account_loses_profile(client, employee):
    from apps.accounts.models import User

    admin = User.objects.create_user("root", password="x", is_staff=True)
    client.force_login(admin)
    EmployeeProfile.objects.create(user=employee, segment="regular", computed_at=timezone.now())

    client.post(reverse("accounts:user_set_active", args=[employee.pk]), {"active": "0"})

    assert not EmployeeProfile.objects.exists()
