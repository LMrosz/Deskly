import pytest
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory

from apps.accounts.decorators import team_lead_required
from apps.reservations.tests.factories import make_user

from .factories import make_team


@team_lead_required
def view(request):
    return HttpResponse("ok")


@pytest.mark.django_db
def test_team_lead_with_team_passes():
    request = RequestFactory().get("/")
    request.user = make_team().lead

    assert view(request).status_code == 200


@pytest.mark.django_db
def test_user_without_team_is_forbidden():
    request = RequestFactory().get("/")
    request.user = make_user()

    with pytest.raises(PermissionDenied):
        view(request)
