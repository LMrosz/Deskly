"""Nocne przeliczenie profili pracowników (zasady: docs/adr/0005).

1. Cechy zachowań osób bez sprzeciwu (`profiling_features.behaviour`).
2. Grupy: k-średnie na cechach ustandaryzowanych, nazwy z `segments`.
3. Ryzyko: średnia prognoza sieci (`no_show_model`) dla typowej rezerwacji
   tej osoby w kolejnym tygodniu.
Profile osób, których nie da się albo nie wolno profilować, są usuwane.
"""

import datetime

import numpy as np
from django.conf import settings
from django.db import transaction
from django.utils.translation import gettext as _

from apps.core import clock

from . import no_show_model
from .exceptions import NotEnoughData
from .kmeans import kmeans
from .models import EmployeeProfile, TrainedModel, save_model
from .profiling_features import PROFILE_FEATURES, behaviour, profiled_users, profiling_window
from .segments import name_segments

SEGMENT_COUNT = 4


def _typical_week(today):
    monday = today + datetime.timedelta(days=7 - today.weekday())
    return [monday + datetime.timedelta(days=n) for n in range(5)]


def _typical_risks(ids, data, today):
    predictor = no_show_model.predictor(today)
    if predictor is None:
        return {}
    week = _typical_week(today)
    rows, owners = [], []
    for user_id in ids:
        hour = data[user_id]["arrival_hour"]
        arrival = datetime.time(int(hour), int(round((hour % 1) * 60)) % 60)
        lead = round(data[user_id]["lead_days"])
        for day in week:
            rows.append((user_id, day, lead, arrival))
            owners.append(user_id)
    probabilities = predictor.probabilities(rows)
    risks = {}
    for user_id, probability in zip(owners, probabilities):
        risks.setdefault(user_id, []).append(probability)
    return {user_id: float(np.mean(values)) for user_id, values in risks.items()}


def build_profiles(today=None):
    if not settings.PROFILING_ENABLED:
        EmployeeProfile.objects.all().delete()
        TrainedModel.objects.filter(kind=TrainedModel.Kind.SEGMENTS).delete()
        raise NotEnoughData(_("Profilowanie jest wyłączone w tej instalacji."))
    today = today or clock.today()
    start, end = profiling_window(today)
    data = behaviour(profiled_users(), start, end)
    EmployeeProfile.objects.exclude(user_id__in=list(data)).delete()
    if len(data) < 2:
        raise NotEnoughData(_("Za mało osób z historią rezerwacji, żeby tworzyć grupy."))

    ids = sorted(data)
    X = np.array([[data[user_id][name] for name in PROFILE_FEATURES] for user_id in ids])
    mean, std = X.mean(axis=0), X.std(axis=0)
    std[std == 0] = 1.0
    k = min(SEGMENT_COUNT, max(1, len(ids) // settings.PROFILING_MIN_GROUP))
    clustering = kmeans((X - mean) / std, k, np.random.default_rng(settings.INSIGHTS_SEED))
    names = name_segments(clustering.centroids)
    risks = _typical_risks(ids, data, today)
    now = clock.now()

    with transaction.atomic():
        EmployeeProfile.objects.filter(user_id__in=ids).delete()
        EmployeeProfile.objects.bulk_create(
            EmployeeProfile(
                user_id=user_id,
                segment=names[label],
                features={name: round(float(value), 3) for name, value in data[user_id].items()},
                no_show_risk=risks.get(user_id),
                computed_at=now,
            )
            for user_id, label in zip(ids, clustering.labels)
        )
    summary = {}
    for label, name in enumerate(names):
        members = clustering.labels == label
        summary[name] = {
            "count": int(members.sum()),
            "mean": {f: round(float(v), 3) for f, v in zip(PROFILE_FEATURES, X[members].mean(axis=0))},
        }
    parameters = {"features": PROFILE_FEATURES, "mean": mean.tolist(), "std": std.tolist(),
                  "centroids": clustering.centroids.tolist(), "names": names}
    return save_model(TrainedModel.Kind.SEGMENTS, parameters, summary, len(ids), now)
