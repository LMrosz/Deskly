import pyotp
import pytest
from django.urls import reverse

from apps.accounts.models import TwoFactorDevice

SECRET = "JBSWY3DPEHPK3PXP"


@pytest.fixture
def protected(employee):
    TwoFactorDevice.objects.create(user=employee, secret=SECRET)
    return employee


def login(client, next_url=None):
    url = reverse("accounts:login") + (f"?next={next_url}" if next_url else "")
    return client.post(url, {"username": "kasia", "password": "secret-pass-1"})


def is_logged_in(client):
    return client.get(reverse("accounts:profile")).status_code == 200


@pytest.mark.django_db
def test_login_without_two_factor_is_one_step(client, employee):
    login(client)

    assert is_logged_in(client)


@pytest.mark.django_db
def test_password_alone_does_not_log_in_protected_user(client, protected):
    response = login(client)

    assert response["Location"] == reverse("accounts:login_verify")
    assert not is_logged_in(client)


@pytest.mark.django_db
def test_correct_code_completes_login_and_keeps_next(client, protected):
    login(client, next_url=reverse("reservations:mine"))

    response = client.post(reverse("accounts:login_verify"), {"code": pyotp.TOTP(SECRET).now()})

    assert response["Location"] == reverse("reservations:mine")
    assert is_logged_in(client)


@pytest.mark.django_db
def test_wrong_code_keeps_user_logged_out(client, protected):
    login(client)

    response = client.post(reverse("accounts:login_verify"), {"code": "000000"})

    assert response.status_code == 200
    assert not is_logged_in(client)


@pytest.mark.django_db
def test_verify_page_without_password_step_redirects_to_login(client):
    assert client.get(reverse("accounts:login_verify"))["Location"] == reverse("accounts:login")


@pytest.mark.django_db
def test_too_many_wrong_codes_require_password_again(client, protected):
    login(client)
    for _ in range(5):
        response = client.post(reverse("accounts:login_verify"), {"code": "000000"})

    assert response["Location"] == reverse("accounts:login")
    good = client.post(reverse("accounts:login_verify"), {"code": pyotp.TOTP(SECRET).now()})
    assert good["Location"] == reverse("accounts:login")
    assert not is_logged_in(client)


@pytest.mark.django_db
def test_backup_code_completes_login_once(client, protected):
    from apps.accounts import two_factor

    code = two_factor.generate_backup_codes(protected)[0]
    login(client)
    client.post(reverse("accounts:login_verify"), {"code": code})
    assert is_logged_in(client)

    client.post(reverse("accounts:logout"))
    login(client)
    client.post(reverse("accounts:login_verify"), {"code": code})
    assert not is_logged_in(client)
