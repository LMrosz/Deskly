import numpy as np

from apps.insights.evolution import evolve


def test_finds_maximum_of_smooth_function():
    target = np.array([1.5, -2.0, 0.5])

    def fitness(pop):
        return -((pop - target) ** 2).sum(axis=1)

    result = evolve(fitness, dims=3, rng=np.random.default_rng(0))

    assert np.allclose(result.best, target, atol=0.15)


def test_best_score_never_gets_worse():
    result = evolve(lambda pop: -np.abs(pop).sum(axis=1), dims=4, rng=np.random.default_rng(1), generations=30)

    assert all(later >= earlier for earlier, later in zip(result.history, result.history[1:]))


def test_handles_step_shaped_fitness():
    def fitness(pop):
        return (pop[:, 0] > 2).astype(float) + (pop[:, 1] < -1).astype(float)

    result = evolve(fitness, dims=2, rng=np.random.default_rng(2))

    assert result.fitness == 2.0


def test_same_seed_gives_same_result():
    def run():
        return evolve(lambda pop: -(pop ** 2).sum(axis=1), dims=2, rng=np.random.default_rng(7), generations=10).best

    assert np.array_equal(run(), run())
