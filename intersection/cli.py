"""Command-line arguments and printed output."""

import argparse
import random
import time

from intersection.light import Direction, TrafficLight
from intersection.simulation import Simulation


def build_parser():
    parser = argparse.ArgumentParser(
        prog="intersection",
        description="Simulate a 4-way intersection with NS and EW traffic.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--duration", type=int, default=60, help="seconds to simulate")
    parser.add_argument("--green", type=int, default=10, help="green time in seconds")
    parser.add_argument("--yellow", type=int, default=3, help="yellow time in seconds")
    parser.add_argument("--all-red", type=int, default=2, help="all-red time in seconds")
    parser.add_argument("--ns-rate", type=float, default=0.3, help="chance of an NS car each second, 0 to 1")
    parser.add_argument("--ew-rate", type=float, default=0.3, help="chance of an EW car each second, 0 to 1")
    parser.add_argument("--seed", type=int, default=argparse.SUPPRESS, help="repeat a run by reusing its seed (default: random)")
    parser.add_argument("--delay", type=float, default=0.0, help="real seconds to pause after each line, 0 to 10")
    return parser


def print_step(sim):
    """Simulate one second and print its light colors and the cars left waiting."""
    second = sim.time
    # Read the colors first: step() moves the light on to the next second.
    ns, ew = sim.light.color(Direction.NS), sim.light.color(Direction.EW)
    sim.step()
    ns_queue, ew_queue = len(sim.queues[Direction.NS]), len(sim.queues[Direction.EW])
    print(f"{second:>5}  {ns.value:<6} {ns_queue:>5}    {ew.value:<6} {ew_queue:>5}", flush=True)


def print_summary(sim):
    print(f"\nSummary after {sim.time} seconds")
    print("     arrived  departed  waiting  avg wait  longest queue")
    for d in Direction:
        wait = sim.average_wait(d)
        wait_text = "-" if wait is None else f"{wait:.1f}s"
        print(
            f"{d.value:<4} {sim.arrived[d]:>7}  {sim.departed[d]:>8}  {len(sim.queues[d]):>7}"
            f"  {wait_text:>8}  {sim.longest_queue[d]:>13}"
        )


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.duration < 1:
        parser.error("--duration must be at least 1")
    if not 0 <= args.delay <= 10:
        parser.error("--delay must be between 0 and 10")

    seed = getattr(args, "seed", None)
    if seed is None:
        seed = random.randrange(1_000_000)
    try:
        light = TrafficLight(args.green, args.yellow, args.all_red)
        sim = Simulation(light, args.ns_rate, args.ew_rate, seed)
    except ValueError as error:
        parser.error(str(error))

    print(f"Seed: {seed}\n")
    print(" time  NS     queue    EW     queue")
    try:
        for _ in range(args.duration):
            print_step(sim)
            time.sleep(args.delay)
    except KeyboardInterrupt:
        print("\nStopped early.")
    print_summary(sim)
