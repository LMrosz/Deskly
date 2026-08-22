import datetime

import pyotp
import pytest

from apps.accounts import two_factor
from apps.accounts.models import TwoFactorDevice

SECRET = "JBSWY3DPEHPK3PXP"


def code_at(moment, secret=SECRET):
    return pyotp.TOTP(secret).at(moment)


@pytest.fixture
def device(employee):
    return TwoFactorDevice.objects.create(user=employee, secret=SECRET)


@pytest.mark.django_db
def test_current_code_is_accepted(device, employee, set_now):
    moment = set_now(2026, 11, 17, 9, 0)

    assert two_factor.verify_code(employee, code_at(moment))


@pytest.mark.django_db
def test_code_from_previous_window_is_accepted(device, employee, set_now):
    moment = set_now(2026, 11, 17, 9, 0)

    assert two_factor.verify_code(employee, code_at(moment - datetime.timedelta(seconds=30)))


@pytest.mark.django_db
def test_old_code_is_rejected(device, employee, set_now):
    moment = set_now(2026, 11, 17, 9, 0)

    assert not two_factor.verify_code(employee, code_at(moment - datetime.timedelta(minutes=5)))


@pytest.mark.django_db
def test_code_cannot_be_used_twice(device, employee, set_now):
    moment = set_now(2026, 11, 17, 9, 0)
    code = code_at(moment)

    assert two_factor.verify_code(employee, code)
    assert not two_factor.verify_code(employee, code)


@pytest.mark.django_db
def test_wrong_format_and_missing_device_are_rejected(employee, set_now):
    set_now(2026, 11, 17, 9, 0)

    assert not two_factor.verify_code(employee, "abc")
    assert not two_factor.verify_code(employee, "123456")


def test_provisioning_uri_names_site_and_user(settings):
    from apps.accounts.models import User

    settings.SITE_NAME = "Biuro"
    uri = two_factor.provisioning_uri(User(username="kasia", email="k@firma.pl"), SECRET)

    assert uri.startswith("otpauth://totp/")
    assert "issuer=Biuro" in uri
    assert "k%40firma.pl" in uri


@pytest.mark.django_db
def test_backup_code_works_once(employee):
    codes = two_factor.generate_backup_codes(employee)

    assert len(codes) == 10
    assert two_factor.use_backup_code(employee, codes[0].upper())
    assert not two_factor.use_backup_code(employee, codes[0])
    assert two_factor.remaining_backup_codes(employee) == 9


@pytest.mark.django_db
def test_new_backup_codes_replace_old_ones(employee):
    old = two_factor.generate_backup_codes(employee)
    two_factor.generate_backup_codes(employee)

    assert not two_factor.use_backup_code(employee, old[1])


@pytest.mark.django_db
def test_backup_codes_are_stored_hashed(employee):
    code = two_factor.generate_backup_codes(employee)[0]

    assert not employee.backup_codes.filter(code_hash__icontains=code.replace("-", "")).exists()
