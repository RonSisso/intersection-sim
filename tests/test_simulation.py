"""Tests for the simulation."""

import pytest

from intersection.light import Color, Direction, TrafficLight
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
    assert sim.departed == {NS: 0, EW: 0}
    assert sim.average_wait(NS) is None


def test_each_direction_uses_its_own_rate_and_queue():
    # EW is red for these 5 seconds, so its cars pile up, oldest first.
    sim = run(5, ns_rate=0, ew_rate=1)
    assert list(sim.queues[NS]) == []
    assert list(sim.queues[EW]) == [0, 1, 2, 3, 4]
    assert sim.arrived == {NS: 0, EW: 5}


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


def test_departures_waits_and_longest_queue_by_hand():
    # EW is green only during seconds 4 and 5 of this 8-second cycle.
    sim = run(8, light=TrafficLight(green=2, yellow=1, all_red=1), ns_rate=0, ew_rate=1)
    # The cars from seconds 0 and 1 left, each after waiting 4 seconds.
    assert sim.departed == {NS: 0, EW: 2}
    assert sim.average_wait(EW) == 4
    assert list(sim.queues[EW]) == [2, 3, 4, 5, 6, 7]
    assert sim.longest_queue == {NS: 0, EW: 6}


def test_cars_leave_only_on_green_one_per_second():
    # A car arrives every second, so there is always one ready to leave.
    sim = Simulation(ns_rate=1, ew_rate=1)
    for _ in range(200):
        colors = {d: sim.light.color(d) for d in Direction}
        before = dict(sim.departed)
        sim.step()
        for d in Direction:
            assert sim.departed[d] - before[d] == (colors[d] is Color.GREEN)


def test_car_arriving_on_green_with_no_queue_does_not_wait():
    sim = run(5, ns_rate=1, ew_rate=0)
    assert sim.departed[NS] == 5
    assert sim.average_wait(NS) == 0
    assert sim.longest_queue[NS] == 0


@pytest.mark.parametrize("seed", range(5))
def test_every_car_has_either_left_or_is_still_queued(seed):
    sim = Simulation(ns_rate=0.2, ew_rate=0.7, seed=seed)
    for _ in range(500):
        sim.step()
        for d in Direction:
            assert sim.arrived[d] == sim.departed[d] + len(sim.queues[d])
