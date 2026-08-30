import pytest
from django.core.exceptions import ValidationError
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


@pytest.mark.django_db
@pytest.mark.parametrize("code", ["B-12", "A1", "P2-B-07"])
def test_valid_desk_codes_pass_validation(code):
    Desk(code=code).full_clean(exclude=["zone"])


@pytest.mark.django_db
@pytest.mark.parametrize("code", ["b-12", "B 12", "B--12", "-B12", "B_12"])
def test_invalid_desk_codes_fail_validation(code):
    with pytest.raises(ValidationError):
        Desk(code=code).full_clean(exclude=["zone"])


@pytest.mark.django_db
def test_each_desk_gets_its_own_qr_token():
    first = Desk.objects.create(code="B-12")
    second = Desk.objects.create(code="B-14")

    assert first.qr_token is not None
    assert first.qr_token != second.qr_token


@pytest.mark.django_db
def test_regenerate_qr_token_replaces_old_token():
    desk = Desk.objects.create(code="B-12")
    old_token = desk.qr_token

    desk.regenerate_qr_token()
    desk.refresh_from_db()

    assert desk.qr_token != old_token



@pytest.mark.django_db
def test_desk_without_coordinates_has_no_map_position():
    desk = Desk.objects.create(code="M-1")
    assert not desk.has_map_position

    desk.map_x, desk.map_y = 0, 3
    assert desk.has_map_position
