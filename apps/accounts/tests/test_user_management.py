import pytest
from django.urls import reverse

from apps.accounts.models import User


@pytest.fixture
def admin_user(db):
    return User.objects.create_user(
        username="admin", password="secret-pass-1", is_staff=True, first_name="Ada", last_name="Admin"
    )


@pytest.fixture
def admin_client(client, admin_user):
    client.force_login(admin_user)
    return client


def test_user_list_is_forbidden_for_employees(employee_client):
    assert employee_client.get(reverse("accounts:users")).status_code == 403


def test_user_list_is_forbidden_for_office_manager(manager_client):
    assert manager_client.get(reverse("accounts:users")).status_code == 403


def test_admin_sees_users(admin_client, employee):
    content = admin_client.get(reverse("accounts:users")).content.decode()

    assert "kasia" in content
    assert "Ada Admin" in content


def test_user_list_is_paginated(admin_client, settings):
    settings.USERS_PAGE_SIZE = 2
    for number in range(3):
        User.objects.create_user(username=f"osoba-{number}")

    response = admin_client.get(reverse("accounts:users"))

    assert len(response.context["page"]) == 2
    assert response.context["page"].paginator.num_pages == 2


def test_admin_searches_users_by_name_and_email(admin_client):
    User.objects.create_user(username="jkowal", first_name="Jan", last_name="Kowalski", email="jan@firma.pl")
    User.objects.create_user(username="anowak", first_name="Anna", last_name="Nowak", email="anna@firma.pl")

    by_name = admin_client.get(reverse("accounts:users"), {"q": "jan kowal"}).context["page"]
    by_email = admin_client.get(reverse("accounts:users"), {"q": "anna@"}).context["page"]

    assert [u.username for u in by_name] == ["jkowal"]
    assert [u.username for u in by_email] == ["anowak"]


def test_admin_filters_users_by_role_and_status(admin_client):
    User.objects.create_user(username="szef", role=User.Role.MANAGEMENT)
    User.objects.create_user(username="byly", is_active=False)

    managers = admin_client.get(reverse("accounts:users"), {"role": "management"}).context["page"]
    inactive = admin_client.get(reverse("accounts:users"), {"status": "inactive"}).context["page"]

    assert [u.username for u in managers] == ["szef"]
    assert [u.username for u in inactive] == ["byly"]


def test_pagination_keeps_search(admin_client, settings):
    settings.USERS_PAGE_SIZE = 1
    for number in range(2):
        User.objects.create_user(username=f"tester-{number}")

    content = admin_client.get(reverse("accounts:users"), {"q": "tester"}).content.decode()

    assert "?q=tester&page=2" in content


def test_navigation_links_user_management_only_for_admin(admin_client, client, employee):
    assert reverse("accounts:users") in admin_client.get(reverse("core:home")).content.decode()

    client.force_login(employee)
    assert reverse("accounts:users") not in client.get(reverse("core:home")).content.decode()


def test_admin_creates_user_with_role(admin_client):
    response = admin_client.post(
        reverse("accounts:user_create"),
        {
            "username": "nowa",
            "first_name": "Nina",
            "last_name": "Nowa",
            "email": "nina@firma.pl",
            "role": "office_manager",
            "language": "en",
            "password1": "Start-haslo-2026",
            "password2": "Start-haslo-2026",
        },
    )

    assert response.status_code == 302
    person = User.objects.get(username="nowa")
    assert person.is_office_manager
    assert person.language == "en"
    assert person.check_password("Start-haslo-2026")
    assert not person.is_staff


def test_creating_user_requires_email(admin_client):
    response = admin_client.post(
        reverse("accounts:user_create"),
        {"username": "bez", "role": "employee", "language": "pl",
         "password1": "Start-haslo-2026", "password2": "Start-haslo-2026"},
    )

    assert response.status_code == 200
    assert not User.objects.filter(username="bez").exists()


def test_employee_cannot_create_users(employee_client):
    assert employee_client.get(reverse("accounts:user_create")).status_code == 403


def test_admin_changes_role_and_details(admin_client, employee):
    response = admin_client.post(
        reverse("accounts:user_edit", args=[employee.pk]),
        {"first_name": "Kasia", "last_name": "Nowak", "email": "kasia@firma.pl",
         "role": "team_lead", "language": "pl"},
    )

    assert response.status_code == 302
    employee.refresh_from_db()
    assert employee.is_team_lead
    assert employee.email == "kasia@firma.pl"


def test_user_list_links_to_edit_page(admin_client, employee):
    content = admin_client.get(reverse("accounts:users")).content.decode()

    assert reverse("accounts:user_edit", args=[employee.pk]) in content


def test_editing_missing_user_returns_404(admin_client):
    assert admin_client.get(reverse("accounts:user_edit", args=[999])).status_code == 404


@pytest.mark.django_db
def test_admin_deactivates_user_and_releases_reservations(admin_client, employee, set_now):
    import datetime

    from apps.reservations.models import Reservation
    from apps.reservations.tests.factories import make_desk, make_reservation

    set_now(2026, 11, 17, 7, 0)
    booked = make_reservation(user=employee, desk=make_desk("A-01"), date=datetime.date(2026, 11, 18))

    response = admin_client.post(reverse("accounts:user_set_active", args=[employee.pk]), {"active": "0"})

    assert response.status_code == 302
    employee.refresh_from_db()
    booked.refresh_from_db()
    assert not employee.is_active
    assert booked.status == Reservation.Status.CANCELLED_ON_TIME


def test_admin_reactivates_user(admin_client, employee):
    employee.is_active = False
    employee.save()

    admin_client.post(reverse("accounts:user_set_active", args=[employee.pk]), {"active": "1"})

    employee.refresh_from_db()
    assert employee.is_active


def test_admin_cannot_deactivate_own_account(admin_client, admin_user):
    admin_client.post(reverse("accounts:user_set_active", args=[admin_user.pk]), {"active": "0"})

    admin_user.refresh_from_db()
    assert admin_user.is_active


def test_deactivation_requires_post(admin_client, employee):
    assert admin_client.get(reverse("accounts:user_set_active", args=[employee.pk])).status_code == 405


def test_admin_sets_new_password(admin_client, employee):
    response = admin_client.post(
        reverse("accounts:user_set_password", args=[employee.pk]),
        {"new_password1": "Reset-haslo-2026", "new_password2": "Reset-haslo-2026"},
    )

    assert response.status_code == 302
    employee.refresh_from_db()
    assert employee.check_password("Reset-haslo-2026")


def test_employee_cannot_set_passwords(employee_client, office_manager):
    url = reverse("accounts:user_set_password", args=[office_manager.pk])

    assert employee_client.post(url, {"new_password1": "x", "new_password2": "x"}).status_code == 403


def test_user_management_is_translated(admin_client, employee):
    admin_client.cookies["django_language"] = "en"

    content = admin_client.get(reverse("accounts:user_edit", args=[employee.pk])).content.decode()

    assert "Account status" in content
    assert "Set new password" in content



@pytest.mark.django_db
def test_admin_resets_two_factor(admin_client, employee):
    from apps.accounts import two_factor
    from apps.accounts.models import TwoFactorDevice

    TwoFactorDevice.objects.create(user=employee, secret="JBSWY3DPEHPK3PXP")
    two_factor.generate_backup_codes(employee)
    page = admin_client.get(reverse("accounts:user_edit", args=[employee.pk]))
    assert reverse("accounts:user_reset_two_factor", args=[employee.pk]) in page.content.decode()

    admin_client.post(reverse("accounts:user_reset_two_factor", args=[employee.pk]))

    assert not two_factor.has_two_factor(employee)
    assert two_factor.remaining_backup_codes(employee) == 0


def test_employee_cannot_reset_two_factor(employee_client, employee):
    response = employee_client.post(reverse("accounts:user_reset_two_factor", args=[employee.pk]))

    assert response.status_code in (302, 403)
