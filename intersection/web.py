"""Local web server: serves the page and simulation runs as JSON.

Run it with `python -m intersection.web`.
"""

import argparse
import json
import random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer
from urllib.parse import parse_qsl, urlsplit

from intersection.light import Direction, TrafficLight
from intersection.simulation import Simulation

HOST = "127.0.0.1"  # Reachable only from this computer.
PAGE = Path(__file__).parent / "static" / "index.html"
MAX_DURATION = 3600

LIGHT_SETTINGS = {"green": int, "yellow": int, "all_red": int}
TRAFFIC_SETTINGS = {"ns_rate": float, "ew_rate": float}
SETTINGS = {"duration": int, "seed": int, **LIGHT_SETTINGS, **TRAFFIC_SETTINGS}


def parse_settings(query):
    """Turn a URL query string into settings, or raise ValueError."""
    settings = {}
    for name, text in parse_qsl(query, keep_blank_values=True):
        if name not in SETTINGS:
            raise ValueError(f"unknown setting: {name}")
        try:
            settings[name] = SETTINGS[name](text)
        except ValueError:
            kind = "a whole number" if SETTINGS[name] is int else "a number"
            raise ValueError(f"{name} must be {kind}, got {text!r}") from None
    return settings


def build_run(settings):
    """Simulate a whole run and return its seed and one frame per second.

    Settings left out use the simulation's own defaults.
    """
    duration = settings.get("duration", 60)
    if not 1 <= duration <= MAX_DURATION:
        raise ValueError(f"duration must be between 1 and {MAX_DURATION}, got {duration}")
    seed = settings.get("seed", random.randrange(1_000_000))

    light = TrafficLight(**{k: v for k, v in settings.items() if k in LIGHT_SETTINGS})
    traffic = {k: v for k, v in settings.items() if k in TRAFFIC_SETTINGS}
    sim = Simulation(light, seed=seed, **traffic)
    return {"seed": seed, "frames": [next_frame(sim) for _ in range(duration)]}


def next_frame(sim):
    """Simulate one second and describe it, with totals since the start."""
    second = sim.time
    # Read the colors first: step() moves the light on to the next second.
    colors = {d: sim.light.color(d).value for d in Direction}
    sim.step()
    frame = {"time": second}
    for d in Direction:
        frame[d.value] = {
            "color": colors[d],
            "arrived": sim.arrived[d],
            "departed": sim.departed[d],
            "waiting": len(sim.queues[d]),
            "average_wait": sim.average_wait(d),
            "longest_queue": sim.longest_queue[d],
        }
    return frame


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            self._send(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif url.path == "/api/run":
            try:
                self._send_json(200, build_run(parse_settings(url.query)))
            except ValueError as error:
                self._send_json(400, {"error": str(error)})
        else:
            self._send_json(404, {"error": "not found"})

    def _send_json(self, status, data):
        self._send(status, "application/json", json.dumps(data).encode())

    def _send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        """Keep the terminal quiet."""


class Server(ThreadingHTTPServer):
    def server_bind(self):
        # The standard version also looks up this computer's network name,
        # which can take several seconds and is not needed here.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="intersection.web", description="Show the simulation in a web browser."
    )
    parser.add_argument("--port", type=int, default=8000, help="port to use (default: 8000)")
    args = parser.parse_args(argv)
    try:
        server = Server((HOST, args.port), Handler)
    except (OSError, OverflowError) as error:
        parser.error(f"cannot use port {args.port}: {error}")

    print(f"Open http://{HOST}:{server.server_port} in your browser. Press Ctrl+C to stop.", flush=True)
    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
