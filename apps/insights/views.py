from django.contrib import messages
from django.core.paginator import Paginator
from django.conf import settings
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.decorators import office_manager_required

from . import fault_model
from .labels import FEATURE_NAMES, FEATURE_REASONS
from .models import TrainedModel, load_model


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
