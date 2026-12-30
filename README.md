# Intersection simulator

A small Python command-line app that simulates a 4-way intersection with two
directions, NS and EW. Cars arrive at random, queue, and leave on green.
**The two directions are never green at the same time.**

It needs Python 3 and uses only the standard library. pytest is needed only to
run the tests.

## Run it

From this folder:

```bash
python3 -m intersection
```

Watch it at five simulated seconds per real second (`Ctrl+C` stops early and
still prints the summary):

```bash
python3 -m intersection --delay 0.2
```

Busier NS traffic with a longer green, repeatable because of the seed:

```bash
python3 -m intersection --duration 300 --ns-rate 0.4 --ew-rate 0.1 --green 20 --seed 1
```

| Option | Default | Meaning |
|---|---|---|
| `--duration` | 60 | Seconds to simulate |
| `--green` | 10 | Green time in seconds |
| `--yellow` | 3 | Yellow time in seconds |
| `--all-red` | 2 | All-red time in seconds, at least 1 |
| `--ns-rate` | 0.3 | Chance of an NS car each second, 0 to 1 |
| `--ew-rate` | 0.3 | Chance of an EW car each second, 0 to 1 |
| `--seed` | random | Repeat a run by reusing its printed seed |
| `--delay` | 0 | Real seconds to pause after each line, 0 to 10 |

## Reading the output

Each line shows the light colors during that second and how many cars are still
waiting at the end of it. The summary's average wait counts only cars that have
left, so it understates delays when many cars are still waiting.

## How it works

The light repeats six phases:

| Phase | NS | EW |
|---|---|---|
| 1 | green | red |
| 2 | yellow | red |
| 3 | red | red |
| 4 | red | green |
| 5 | red | yellow |
| 6 | red | red |

The light is always in exactly one phase, and no phase has two greens. As a
second guard, the light raises an error if both directions are ever green.

Each second, in order: cars arrive, one car leaves each queue that has green,
statistics are recorded, and the light advances.

- `intersection/light.py`: phases, timing and the safety rule
- `intersection/simulation.py`: queues, arrivals, departures and statistics
- `intersection/cli.py`: options and printed output

## Simplifications

- NS and EW each have one combined queue.
- At most one car arrives per direction per second, and at most one leaves.
- Cars leave only on green, never on yellow.
- Light timings are fixed and the same for both directions.
- There are no turns or pedestrians.

With the default timings each direction is green for a third of the time, so
arrival rates above about 0.33 make its queue keep growing.

## Run the tests

```bash
python3 -m venv .venv
```

```bash
.venv/bin/python -m pip install pytest
```

```bash
.venv/bin/python -m pytest
```
