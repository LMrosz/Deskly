import datetime
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.utils.translation import gettext as _
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.core import clock
from apps.desks.layout import build_plan, plan_zone
from apps.desks.models import Desk, Zone
from apps.desks.views import filter_by_zone

from .exceptions import (
    BookingError,
    CancellationError,
    CheckInError,
    CheckOutError,
    CheckInTooLate,
    UserAlreadyHasReservation,
    WrongDeskScanned,
)
from .forms import DayForm, ReservationForm
from .rules import default_booking_day, open_arrival_times
from .tokens import read_cancel_token
from .selectors import MapState, free_desks, map_desks, upcoming_reservations
from .models import Reservation
from .services import (
    cancel_reservation,
    check_in,
    check_out,
    create_reservation,
    move_and_check_in,
    swap_desk,
)


@login_required
def my_reservations(request):
    from apps.teams.selectors import upcoming_team_days

    today = clock.today()
    reservations = upcoming_reservations(request.user, today)
    booked_dates = {reservation.date for reservation in reservations}
    team_days = [
        {"day": day, "booked": day.date in booked_dates}
        for day in upcoming_team_days(request.user, today)
    ]
    return render(
        request,
        "reservations/my_reservations.html",
        {"reservations": reservations, "team_days": team_days, "today": today},
    )


def _existing_booking(user, day):
    return (
        Reservation.objects.filter(user=user, date=day, status__in=Reservation.HOLDING_STATUSES)
        .select_related("desk")
        .first()
    )


@login_required
def new_reservation(request):
    """WF-01: wolne stanowiska na wybrany dzień i wybór godziny przyjścia."""
    day_form = DayForm(request.GET or {"date": default_booking_day()})
    day = day_form.cleaned_data["date"] if day_form.is_valid() else default_booking_day()
    closed = not open_arrival_times(day)
    selected_zone = request.GET.get("zone", "")

    desks = filter_by_zone(free_desks(day), selected_zone) if not closed else Desk.objects.none()
    page = Paginator(desks, settings.DESKS_PAGE_SIZE).get_page(request.GET.get("page"))
    return render(
        request,
        "reservations/new_reservation.html",
        {
            "day_form": day_form,
            "day": day,
            "page": page,
            "zones": Zone.objects.all(),
            "selected_zone": selected_zone,
            "query": urlencode({"date": day.isoformat(), "zone": selected_zone}),
            "closed": closed,
            "existing": _existing_booking(request.user, day),
            "next_day": (day + datetime.timedelta(days=1)).isoformat(),
            "reservation_form": ReservationForm(
                auto_id=False, preferred_arrival=request.user.preferred_arrival_time, day=day
            ),
        },
    )


@login_required
def office_map(request):
    """Plan strefy na wybrany dzień: wolne, zajęte, własne i niedostępne stanowiska."""
    day_form = DayForm(request.GET or {"date": default_booking_day()})
    day = day_form.cleaned_data["date"] if day_form.is_valid() else default_booking_day()
    closed = not open_arrival_times(day)
    selected_zone, zone_choices, desks = plan_zone(request.GET.get("zone", ""))
    plan = build_plan(desks)
    items = map_desks(plan, day, request.user)
    code = request.GET.get("desk")
    selected = next((item for item in items if item.desk.code == code), None)
    return render(
        request,
        "reservations/office_map.html",
        {
            "day_form": day_form,
            "day": day,
            "plan": plan,
            "desks": items,
            "selected": selected,
            "zone_choices": zone_choices,
            "selected_zone": selected_zone,
            "states": MapState,
            "query": urlencode({"date": day.isoformat(), "zone": selected_zone}),
            "closed": closed,
            "existing": _existing_booking(request.user, day),
            "next_day": (day + datetime.timedelta(days=1)).isoformat(),
            "reservation_form": ReservationForm(
                auto_id=False, preferred_arrival=request.user.preferred_arrival_time, day=day
            ),
        },
    )


@login_required
@require_POST
def create(request):
    form = ReservationForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Niepoprawne dane rezerwacji."))
        return redirect("reservations:new")

    data = form.cleaned_data
    try:
        reservation = create_reservation(
            request.user, data["desk"], data["date"], data["arrival_time"]
        )
    except UserAlreadyHasReservation as error:
        return render(
            request,
            "reservations/swap_offer.html",
            {"existing": error.existing, "desk": data["desk"]},
        )
    except BookingError as error:
        messages.error(request, str(error))
        return redirect(
            reverse("reservations:new") + "?" + urlencode({"date": data["date"]})
        )

    messages.success(
        request,
        _(
            "Zarezerwowano stanowisko %(desk)s na %(date)s. "
            "Potwierdź obecność do %(deadline)s."
        )
        % {
            "desk": reservation.desk,
            "date": f"{reservation.date:%d.%m.%Y}",
            "deadline": f"{clock.localtime(reservation.confirmation_deadline):%H:%M}",
        },
    )
    return redirect("reservations:mine")


@login_required
@require_POST
def swap(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk, user=request.user)
    desk = get_object_or_404(Desk, code=request.POST.get("desk", ""))
    try:
        swap_desk(reservation, desk)
    except BookingError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            _("Zamieniono stanowisko na %(desk)s na %(date)s.")
            % {"desk": desk, "date": f"{reservation.date:%d.%m.%Y}"},
        )
    return redirect("reservations:mine")


@login_required
def scan(request, token):
    """Strona otwierana po zeskanowaniu kodu QR stanowiska."""
    desk = get_object_or_404(Desk.objects.select_related("zone"), qr_token=token)
    today = clock.today()
    mine = (
        Reservation.objects.filter(
            user=request.user,
            date=today,
            status__in=(*Reservation.HOLDING_STATUSES, Reservation.Status.CHECKED_OUT),
        )
        .select_related("desk")
        .order_by("-pk")
        .first()
    )
    # Co pokazać: przycisk ma sens tylko przy aktywnej (niepotwierdzonej) rezerwacji.
    if not desk.is_operational:
        state = "out_of_order"
    elif mine is None:
        state = "no_reservation"
    else:
        state = mine.status
    can_book = (
        state == "no_reservation"
        and bool(open_arrival_times(today))
        and free_desks(today).filter(pk=desk.pk).exists()
    )
    return render(
        request,
        "reservations/scan.html",
        {"desk": desk, "reservation": mine, "state": state, "can_book": can_book, "today": today},
    )


@login_required
@require_POST
def check_in_view(request, token):
    """WF-02: potwierdzenie obecności po zeskanowaniu kodu QR stanowiska."""
    desk = get_object_or_404(Desk, qr_token=token)
    try:
        reservation = check_in(request.user, desk)
    except WrongDeskScanned as error:
        return render(
            request,
            "reservations/wrong_desk.html",
            {
                "reservation": error.reservation,
                "desk": desk,
                "desk_is_free": free_desks(error.reservation.date)
                .filter(pk=desk.pk)
                .exists(),
            },
        )
    except CheckInTooLate as error:
        # Kryterium WF-02: po zwolnieniu pokazujemy listę wolnych stanowisk.
        messages.error(request, str(error))
        return redirect(
            reverse("reservations:new")
            + "?"
            + urlencode({"date": error.reservation.date.isoformat()})
        )
    except CheckInError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            _("Potwierdzono obecność przy stanowisku %(desk)s o %(time)s. Miłej pracy!")
            % {
                "desk": reservation.desk,
                "time": f"{clock.localtime(reservation.checked_in_at):%H:%M}",
            },
        )
    return redirect("reservations:mine")


@login_required
@require_POST
def move_and_check_in_view(request, token):
    """Przeniesienie rezerwacji na zeskanowane stanowisko – tylko za zgodą."""
    desk = get_object_or_404(Desk, qr_token=token)
    reservation = get_object_or_404(
        Reservation,
        user=request.user,
        date=clock.today(),
        status=Reservation.Status.ACTIVE,
    )
    try:
        reservation = move_and_check_in(reservation, desk)
    except (BookingError, CheckInError) as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            _("Przeniesiono rezerwację na %(desk)s i potwierdzono obecność.")
            % {"desk": desk},
        )
    return redirect("reservations:mine")


@login_required
@require_POST
def check_out_view(request, pk):
    """Zwolnienie stanowiska po pracy – biurko wraca do puli na resztę dnia."""
    reservation = get_object_or_404(Reservation, pk=pk, user=request.user)
    try:
        reservation = check_out(reservation)
    except CheckOutError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            _("Zwolniono stanowisko %(desk)s. Dziękujemy – ktoś inny może z niego skorzystać.")
            % {"desk": reservation.desk},
        )
    return redirect("reservations:mine")


@login_required
@require_POST
def cancel(request, pk):
    """WF-04: anulowanie z listy rezerwacji."""
    reservation = get_object_or_404(Reservation, pk=pk, user=request.user)
    try:
        reservation = cancel_reservation(reservation)
    except CancellationError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            _(
                "Anulowano rezerwację stanowiska %(desk)s na %(date)s. "
                "Dziękujemy – biurko jest już wolne dla innych."
            )
            % {"desk": reservation.desk, "date": f"{reservation.date:%d.%m.%Y}"},
        )
    return redirect("reservations:mine")


def cancel_by_token(request, token):
    """Anulowanie z przypomnienia e-mail, bez logowania (WF-04, ≤ 2 dotknięcia).

    GET pokazuje rezerwację i przycisk, POST anuluje. Sam link nic nie zmienia,
    więc podgląd linku w programie pocztowym nie anuluje rezerwacji.
    """
    data = read_cancel_token(token)
    if data is None:
        raise Http404
    reservation_id, user_id = data
    reservation = get_object_or_404(
        Reservation.objects.select_related("desk"), pk=reservation_id, user_id=user_id
    )

    error = None
    cancelled = False
    if request.method == "POST":
        try:
            reservation = cancel_reservation(reservation)
            cancelled = True
        except CancellationError as exc:
            error = str(exc)
    return render(
        request,
        "reservations/cancel_by_token.html",
        {"reservation": reservation, "cancelled": cancelled, "error": error},
    )
