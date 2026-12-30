"""Tests for the traffic light."""

from itertools import product

import pytest

from intersection.light import Color, Direction, TrafficLight, UnsafeLightError, check_safe

G, Y, R = Color.GREEN, Color.YELLOW, Color.RED


def record(light, seconds):
    """Return the (NS, EW) colors shown during each second."""
    shown = []
    for _ in range(seconds):
        shown.append((light.color(Direction.NS), light.color(Direction.EW)))
        light.tick()
    return shown


def test_cycle_order_and_durations():
    one_cycle = (
        [(G, R)] * 4 + [(Y, R)] * 2 + [(R, R)] * 1
        + [(R, G)] * 4 + [(R, Y)] * 2 + [(R, R)] * 1
    )
    light = TrafficLight(green=4, yellow=2, all_red=1)
    assert record(light, 3 * len(one_cycle)) == one_cycle * 3


@pytest.mark.parametrize("green, yellow, all_red", list(product([1, 2, 7], repeat=3)))
def test_directions_are_never_both_green(green, yellow, all_red):
    cycle_length = 2 * (green + yellow + all_red)
    shown = record(TrafficLight(green, yellow, all_red), 10 * cycle_length)

    assert (G, G) not in shown
    # Both directions do get a green, so the check above is meaningful.
    assert (G, R) in shown
    assert (R, G) in shown


def test_safety_check_rejects_only_double_green():
    for ns, ew in product(Color, repeat=2):
        if (ns, ew) == (G, G):
            with pytest.raises(UnsafeLightError):
                check_safe(ns, ew)
        else:
            check_safe(ns, ew)


def test_light_refuses_an_unsafe_cycle(monkeypatch):
    monkeypatch.setattr("intersection.light.CYCLE", ((G, G),))
    with pytest.raises(UnsafeLightError):
        TrafficLight().color(Direction.NS)


@pytest.mark.parametrize("name", ["green", "yellow", "all_red"])
@pytest.mark.parametrize("value", [0, -1, 1.5, "3", True])
def test_invalid_durations_are_rejected(name, value):
    with pytest.raises(ValueError, match=name):
        TrafficLight(**{name: value})
