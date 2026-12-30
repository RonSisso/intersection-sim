"""Car queues, arrivals, departures and statistics."""

import random
from collections import deque

from intersection.light import Direction


class Simulation:
    """Cars arriving at the intersection, one queue per direction.

    Each rate is the chance (0 to 1) that a car arrives in that direction
    during one second. The same seed always gives the same arrivals.
    """

    def __init__(self, ns_rate=0.3, ew_rate=0.3, seed=None):
        for name, rate in (("ns_rate", ns_rate), ("ew_rate", ew_rate)):
            if not 0 <= rate <= 1:
                raise ValueError(f"{name} must be between 0 and 1, got {rate!r}")

        self._rates = {Direction.NS: ns_rate, Direction.EW: ew_rate}
        self._random = random.Random(seed)
        self.time = 0
        # A waiting car is stored as the second it arrived, oldest first.
        self.queues = {direction: deque() for direction in Direction}
        self.arrived = {direction: 0 for direction in Direction}

    def step(self):
        """Simulate one second."""
        self._add_arrivals()
        self.time += 1

    def _add_arrivals(self):
        for direction, rate in self._rates.items():
            # random() is below 1, so rate 0 never adds a car and rate 1 always does.
            if self._random.random() < rate:
                self.queues[direction].append(self.time)
                self.arrived[direction] += 1
