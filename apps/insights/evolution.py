"""Prosty algorytm ewolucyjny dla wektorów liczb rzeczywistych.

Nadaje się tam, gdzie miara jakości nie ma gradientu – np. „ile z 5
wskazanych stanowisk naprawdę się zepsuło” zmienia się skokowo. Każde
pokolenie: najlepsi przechodzą bez zmian (elityzm), rodziców wybiera turniej,
dziecko to losowa mieszanka rodziców plus mutacja gaussowska, której siła
maleje z czasem.
"""

from dataclasses import dataclass, field

import numpy as np


@dataclass
class EvolutionResult:
    best: np.ndarray
    fitness: float
    history: list = field(default_factory=list)  # najlepszy wynik w kolejnych pokoleniach


def evolve(
    fitness,
    dims,
    rng,
    population=60,
    generations=80,
    elite=4,
    tournament=3,
    sigma=0.6,
    sigma_decay=0.97,
):
    """`fitness` dostaje macierz [osobnik, gen] i zwraca wektor wyników (im więcej, tym lepiej)."""
    pop = rng.normal(0.0, 1.0, (population, dims))
    best, best_fit, history = None, -np.inf, []
    children = population - elite
    for _ in range(generations):
        scores = np.asarray(fitness(pop), dtype=float)
        order = np.argsort(-scores)
        if scores[order[0]] > best_fit:
            best, best_fit = pop[order[0]].copy(), float(scores[order[0]])
        history.append(best_fit)

        def tournament_winners():
            entrants = rng.integers(0, population, (children, tournament))
            return pop[entrants[np.arange(children), np.argmax(scores[entrants], axis=1)]]

        mother, father = tournament_winners(), tournament_winners()
        mix = rng.random((children, dims))
        offspring = mix * mother + (1 - mix) * father + rng.normal(0.0, sigma, (children, dims))
        pop = np.vstack([pop[order[:elite]], offspring])
        sigma *= sigma_decay
    return EvolutionResult(best, best_fit, history)
