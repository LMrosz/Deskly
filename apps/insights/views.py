import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.conf import settings
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.decorators import office_manager_required, statistics_required
from apps.reports.kpi import working_days
from apps.core import clock

from . import fault_model, no_show_model
from .labels import FEATURE_NAMES, FEATURE_REASONS, PROFILE_FEATURE_NAMES, format_feature
from .models import EmployeeProfile, TrainedModel, load_model
from .profiling_features import PROFILE_FEATURES
from .segments import SEGMENTS


# Poniżej tego model niewiele lepszy od losowania – mówimy o tym wprost.
WEAK_LIFT = 1.2


@office_manager_required
def fault_forecast(request):
    """Lista stanowisk do sprawdzenia, zanim się zepsują."""
    model = load_model(TrainedModel.Kind.FAULT_RISK)
    risks = fault_model.forecast() if model else None
    page = None
    if risks is not None:
        k = model.metrics.get("k", fault_model.top_k(len(risks)))
        rows = [
            {
                "risk": risk,
                "percent": round(risk.probability * 100),
                "to_check": position < k,
                "reason": FEATURE_REASONS[risk.reason],
            }
            for position, risk in enumerate(risks)
        ]
        page = Paginator(rows, settings.DESKS_PAGE_SIZE).get_page(request.GET.get("page"))
    weights = []
    if model:
        weights = [
            {"name": FEATURE_NAMES[name], "weight": weight, "percent": round(abs(weight) * 100)}
            for name, weight in zip(model.parameters["features"], model.parameters["weights"])
        ]
    return render(
        request,
        "insights/fault_forecast.html",
        {
            "model": model,
            "page": page,
            "feature_names": FEATURE_NAMES.values(),
            "weights": weights,
            "metrics": model.metrics if model else {},
            "horizon_days": model.metrics.get("horizon_days") if model else settings.FAULT_HORIZON_DAYS,
            "weak": bool(model) and (model.metrics.get("lift") or 0) < WEAK_LIFT,
        },
    )


@require_POST
@office_manager_required
def retrain_fault_model(request):
    try:
        fault_model.train()
    except fault_model.NotEnoughData as error:
        messages.error(request, _("Nie udało się wytrenować modelu: %(reason)s") % {"reason": error})
    else:
        messages.success(request, _("Model prognozy usterek został wytrenowany na aktualnej historii."))
    return redirect("insights:faults")


def _in_order(values):
    """Cechy w stałej kolejności – jsonb w Postgresie nie zachowuje kolejności kluczy."""
    return [(name, values[name]) for name in PROFILE_FEATURES if name in values]


def _profile_rows(profile, segments_model):
    office = dict(zip(segments_model.parameters["features"], segments_model.parameters["mean"])) if segments_model else {}
    return [
        {
            "name": PROFILE_FEATURE_NAMES[name],
            "mine": format_feature(name, value),
            "office": format_feature(name, office.get(name)),
        }
        for name, value in _in_order(profile.features)
    ]


@login_required
def my_profile(request):
    """Własny profil pracownika z klauzulą informacyjną i prawem sprzeciwu (ADR 0005)."""
    user = request.user
    profile = EmployeeProfile.objects.filter(user=user).first()
    segments_model = load_model(TrainedModel.Kind.SEGMENTS)
    no_show = load_model(TrainedModel.Kind.NO_SHOW)
    return render(
        request,
        "insights/my_profile.html",
        {
            "enabled": settings.PROFILING_ENABLED,
            "profile": profile,
            "segment": SEGMENTS.get(profile.segment) if profile else None,
            "rows": _profile_rows(profile, segments_model) if profile else [],
            "risk_percent": round(profile.no_show_risk * 100) if profile and profile.no_show_risk is not None else None,
            "office_percent": round(no_show.parameters["base_rate"] * 100) if no_show else None,
            "history_days": settings.PROFILING_HISTORY_DAYS,
            "min_group": settings.PROFILING_MIN_GROUP,
            "controller": settings.DATA_CONTROLLER,
            "contact": settings.PRIVACY_CONTACT,
        },
    )


@require_POST
@login_required
def object_to_profiling(request):
    """Art. 21 RODO: sprzeciw działa od razu – profil znika, dane wypadają z nauki."""
    user = request.user
    user.profiling_objected_at = clock.now()
    user.save(update_fields=["profiling_objected_at"])
    EmployeeProfile.objects.filter(user=user).delete()
    messages.success(request, _("Przyjęliśmy sprzeciw. Twój profil został usunięty i nie będzie tworzony."))
    return redirect("insights:me")


@require_POST
@login_required
def withdraw_objection(request):
    user = request.user
    user.profiling_objected_at = None
    user.save(update_fields=["profiling_objected_at"])
    messages.success(request, _("Sprzeciw wycofany. Profil powstanie przy najbliższym nocnym przeliczeniu."))
    return redirect("insights:me")


@statistics_required
def segments(request):
    """Zestawienie zbiorcze dla planowania – bez nazwisk, małe grupy ukryte (ADR 0005)."""
    model = load_model(TrainedModel.Kind.SEGMENTS) if settings.PROFILING_ENABLED else None
    groups = []
    if model:
        for key, group in sorted(model.metrics.items(), key=lambda item: -item[1]["count"]):
            visible = group["count"] >= settings.PROFILING_MIN_GROUP
            groups.append(
                {
                    "segment": SEGMENTS[key],
                    "count": group["count"] if visible else None,
                    "features": [
                        (PROFILE_FEATURE_NAMES[name], format_feature(name, value))
                        for name, value in _in_order(group["mean"])
                    ] if visible else [],
                }
            )
    today = clock.today()
    upcoming = working_days(today + datetime.timedelta(days=1), today + datetime.timedelta(days=7))
    forecast = no_show_model.expected_wasted(upcoming) if settings.PROFILING_ENABLED else None
    no_show = load_model(TrainedModel.Kind.NO_SHOW)
    return render(
        request,
        "insights/segments.html",
        {
            "enabled": settings.PROFILING_ENABLED,
            "model": model,
            "groups": groups,
            "min_group": settings.PROFILING_MIN_GROUP,
            "forecast": [
                {"day": day, "reservations": count, "expected": round(expected),
                 "percent": round(expected / count * 100) if count else 0}
                for day, count, expected in forecast or []
            ],
            "no_show": no_show,
        },
    )
