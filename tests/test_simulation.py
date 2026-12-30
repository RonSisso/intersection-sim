"""Tests for the simulation."""

import pytest

from intersection.light import Direction
from intersection.simulation import Simulation

NS, EW = Direction.NS, Direction.EW


def run(seconds, **options):
    """Return a simulation that has run for the given time."""
    sim = Simulation(**options)
    for _ in range(seconds):
        sim.step()
    return sim


def test_starts_empty():
    sim = Simulation()
    assert sim.time == 0
    assert not sim.queues[NS] and not sim.queues[EW]
    assert sim.arrived == {NS: 0, EW: 0}


def test_each_direction_uses_its_own_rate_and_queue():
    sim = run(5, ns_rate=1, ew_rate=0)
    # One NS car per second, oldest first, and no EW cars.
    assert list(sim.queues[NS]) == [0, 1, 2, 3, 4]
    assert list(sim.queues[EW]) == []
    assert sim.arrived == {NS: 5, EW: 0}


def test_same_seed_gives_same_arrivals():
    assert run(200, seed=7).queues == run(200, seed=7).queues


def test_different_seeds_give_different_arrivals():
    assert run(200, seed=7).queues != run(200, seed=8).queues


def test_arrivals_roughly_match_the_rates():
    sim = run(10_000, ns_rate=0.2, ew_rate=0.6, seed=1)
    assert sim.arrived[NS] == pytest.approx(2_000, rel=0.1)
    assert sim.arrived[EW] == pytest.approx(6_000, rel=0.1)


@pytest.mark.parametrize("name", ["ns_rate", "ew_rate"])
@pytest.mark.parametrize("rate", [-0.1, 1.1, float("nan")])
def test_invalid_rates_are_rejected(name, rate):
    with pytest.raises(ValueError, match=name):
        Simulation(**{name: rate})
