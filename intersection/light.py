"""Traffic light phases, timing and the safety rule."""

from enum import Enum


class Direction(Enum):
    NS = "NS"
    EW = "EW"


class Color(Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


# The full cycle, in order: (NS color, EW color).
# The light is always in exactly one of these phases.
CYCLE = (
    (Color.GREEN, Color.RED),
    (Color.YELLOW, Color.RED),
    (Color.RED, Color.RED),
    (Color.RED, Color.GREEN),
    (Color.RED, Color.YELLOW),
    (Color.RED, Color.RED),
)


class UnsafeLightError(RuntimeError):
    """Raised if both directions would be green at the same time."""


def check_safe(ns, ew):
    """Raise UnsafeLightError if both colors are green."""
    if ns is Color.GREEN and ew is Color.GREEN:
        raise UnsafeLightError("NS and EW are both green")


class TrafficLight:
    """A fixed-time light that starts at the beginning of NS green.

    Durations are whole seconds of at least 1. One tick is one second.
    """

    def __init__(self, green=10, yellow=3, all_red=2):
        for name, value in (("green", green), ("yellow", yellow), ("all_red", all_red)):
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a whole number of at least 1, got {value!r}")

        # One duration per phase in CYCLE; each direction uses the same times.
        self._durations = (green, yellow, all_red) * 2
        self._phase = 0
        self._elapsed = 0

    def color(self, direction):
        """Return the current color for a direction."""
        ns, ew = CYCLE[self._phase]
        check_safe(ns, ew)
        return ns if direction is Direction.NS else ew

    def tick(self):
        """Advance time by one second, moving to the next phase when due."""
        self._elapsed += 1
        if self._elapsed == self._durations[self._phase]:
            self._phase = (self._phase + 1) % len(CYCLE)
            self._elapsed = 0
