import pytest
from django.db import IntegrityError

from apps.desks.models import Desk


@pytest.mark.django_db
def test_desk_string_is_its_code():
    desk = Desk.objects.create(code="B-12")

    assert str(desk) == "B-12"


@pytest.mark.django_db
def test_desk_code_must_be_unique():
    Desk.objects.create(code="B-12")

    with pytest.raises(IntegrityError):
        Desk.objects.create(code="B-12")


@pytest.mark.django_db
def test_desks_are_ordered_by_code():
    Desk.objects.create(code="B-14")
    Desk.objects.create(code="A-01")

    assert [d.code for d in Desk.objects.all()] == ["A-01", "B-14"]


@pytest.mark.django_db
def test_new_desk_is_operational():
    desk = Desk.objects.create(code="B-12")

    assert desk.is_operational


@pytest.mark.django_db
def test_out_of_order_desk_is_not_operational():
    desk = Desk.objects.create(code="B-12", status=Desk.Status.OUT_OF_ORDER)

    assert not desk.is_operational
