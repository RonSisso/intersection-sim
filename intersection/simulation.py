"""Car queues, arrivals, departures and statistics."""

import random
from collections import deque

from intersection.light import Color, Direction, TrafficLight


class Simulation:
    """Cars arriving at and leaving the intersection, one queue per direction.

    Each rate is the chance (0 to 1) that a car arrives in that direction
    during one second. The same seed always gives the same arrivals.
    On green, one car per second leaves from the front of the queue.
    """

    def __init__(self, light=None, ns_rate=0.3, ew_rate=0.3, seed=None):
        for name, rate in (("ns_rate", ns_rate), ("ew_rate", ew_rate)):
            if not 0 <= rate <= 1:
                raise ValueError(f"{name} must be between 0 and 1, got {rate!r}")

        self._rates = {Direction.NS: ns_rate, Direction.EW: ew_rate}
        self._random = random.Random(seed)
        self.light = light if light is not None else TrafficLight()
        self.time = 0
        # A waiting car is stored as the second it arrived, oldest first.
        self.queues = {direction: deque() for direction in Direction}
        self.arrived = {direction: 0 for direction in Direction}
        self.departed = {direction: 0 for direction in Direction}
        # Most cars left waiting at the end of any second.
        self.longest_queue = {direction: 0 for direction in Direction}
        self._total_wait = {direction: 0 for direction in Direction}

    def step(self):
        """Simulate one second."""
        self._add_arrivals()
        self._release_departures()
        for direction, queue in self.queues.items():
            self.longest_queue[direction] = max(self.longest_queue[direction], len(queue))
        self.light.tick()
        self.time += 1

    def average_wait(self, direction):
        """Return the mean wait in seconds of departed cars, or None if none left."""
        if self.departed[direction] == 0:
            return None
        return self._total_wait[direction] / self.departed[direction]

    def _add_arrivals(self):
        for direction, rate in self._rates.items():
            # random() is below 1, so rate 0 never adds a car and rate 1 always does.
            if self._random.random() < rate:
                self.queues[direction].append(self.time)
                self.arrived[direction] += 1

    def _release_departures(self):
        for direction, queue in self.queues.items():
            if self.light.color(direction) is Color.GREEN and queue:
                arrival_time = queue.popleft()
                self.departed[direction] += 1
                self._total_wait[direction] += self.time - arrival_time
