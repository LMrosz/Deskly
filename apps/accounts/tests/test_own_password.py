import pytest
from django.urls import reverse

from apps.accounts.models import User


@pytest.fixture
def admin_client(client, db):
    admin = User.objects.create_user("root", password="Root-pass-123", is_staff=True)
    client.force_login(admin)
    client.admin = admin
    return client


def test_own_account_links_to_profile_password_change(admin_client):
    content = admin_client.get(reverse("accounts:user_edit", args=[admin_client.admin.pk])).content.decode()

    assert reverse("accounts:password_change") in content
    assert reverse("accounts:user_set_password", args=[admin_client.admin.pk]) not in content


def test_setting_own_password_via_user_admin_redirects_and_keeps_session(admin_client):
    url = reverse("accounts:user_set_password", args=[admin_client.admin.pk])

    response = admin_client.post(url, {"new_password1": "Other-pass-456", "new_password2": "Other-pass-456"})

    assert response["Location"] == reverse("accounts:password_change")
    admin_client.admin.refresh_from_db()
    assert admin_client.admin.check_password("Root-pass-123")
    assert admin_client.get(reverse("accounts:users")).status_code == 200


def test_other_user_password_form_cancels_back_to_that_user(admin_client):
    person = User.objects.create_user("p1", password="x")

    content = admin_client.get(reverse("accounts:user_set_password", args=[person.pk])).content.decode()

    assert f'href="{reverse("accounts:user_edit", args=[person.pk])}"' in content
