import pyotp
import pytest
from django.urls import reverse

from apps.accounts.models import TwoFactorDevice


def test_security_page_shows_qr_and_key(employee_client):
    response = employee_client.get(reverse("accounts:security"))

    content = response.content.decode()
    assert "<svg" in content
    assert response.context["secret"] in content


def test_pending_key_survives_page_reload(employee_client):
    first = employee_client.get(reverse("accounts:security")).context["secret"]

    assert employee_client.get(reverse("accounts:security")).context["secret"] == first


@pytest.mark.django_db
def test_correct_code_enables_two_factor_and_shows_backup_codes(employee_client, employee):
    secret = employee_client.get(reverse("accounts:security")).context["secret"]

    response = employee_client.post(reverse("accounts:security"), {"code": pyotp.TOTP(secret).now()}, follow=True)

    assert TwoFactorDevice.objects.get(user=employee).secret == secret
    assert len(response.context["new_backup_codes"]) == 10
    again = employee_client.get(reverse("accounts:security"))
    assert again.context["new_backup_codes"] is None


@pytest.mark.django_db
def test_wrong_code_does_not_enable_two_factor(employee_client, employee):
    employee_client.get(reverse("accounts:security"))

    response = employee_client.post(reverse("accounts:security"), {"code": "000000"})

    assert response.status_code == 200
    assert not TwoFactorDevice.objects.filter(user=employee).exists()



@pytest.fixture
def enabled(employee):
    TwoFactorDevice.objects.create(user=employee, secret=pyotp.random_base32())
    return employee


def disable(client, password, code):
    return client.post(
        reverse("accounts:security_disable"), {"disable-password": password, "disable-code": code}
    )


@pytest.mark.django_db
def test_password_and_code_disable_two_factor(employee_client, enabled):
    code = pyotp.TOTP(enabled.two_factor.secret).now()

    response = disable(employee_client, "secret-pass-1", code)

    assert response.status_code == 302
    assert not TwoFactorDevice.objects.filter(user=enabled).exists()


@pytest.mark.django_db
@pytest.mark.parametrize("password,good_code", [("wrong-pass", True), ("secret-pass-1", False)])
def test_disable_needs_both_password_and_code(employee_client, enabled, password, good_code):
    code = pyotp.TOTP(enabled.two_factor.secret).now() if good_code else "000000"

    response = disable(employee_client, password, code)

    assert response.status_code == 400
    assert TwoFactorDevice.objects.filter(user=enabled).exists()



@pytest.mark.django_db
def test_new_backup_codes_replace_old_ones(employee_client, enabled):
    from apps.accounts import two_factor

    old = two_factor.generate_backup_codes(enabled)
    code = pyotp.TOTP(enabled.two_factor.secret).now()

    response = employee_client.post(reverse("accounts:security_backup_codes"), {"codes-code": code}, follow=True)

    new = response.context["new_backup_codes"]
    assert len(new) == 10 and not set(new) & set(old)
    assert not two_factor.use_backup_code(enabled, old[0])


@pytest.mark.django_db
def test_backup_codes_stay_without_valid_code(employee_client, enabled):
    from apps.accounts import two_factor

    old = two_factor.generate_backup_codes(enabled)

    employee_client.post(reverse("accounts:security_backup_codes"), {"codes-code": "000000"})

    assert two_factor.use_backup_code(enabled, old[0])
