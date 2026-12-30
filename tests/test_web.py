"""Tests for the web server."""

import json
import re
import threading
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from intersection.cli import build_parser
from intersection.web import HOST, PAGE, SETTINGS, Handler, Server, main


@pytest.fixture(scope="module")
def base_url():
    """Run the real server on a free port."""
    with Server((HOST, 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield f"http://{HOST}:{server.server_port}"
        server.shutdown()


def get_run(base_url, query=""):
    with urlopen(f"{base_url}/api/run?{query}") as response:
        return json.load(response)


def get_error(url):
    with pytest.raises(HTTPError) as error_info:
        urlopen(url)
    with error_info.value as response:
        return response.code, json.load(response)["error"]


def test_serves_the_page(base_url):
    with urlopen(base_url) as response:
        assert response.headers["Content-Type"] == "text/html; charset=utf-8"
        assert "<title>Intersection simulator</title>" in response.read().decode()


def test_run_uses_every_setting(base_url):
    run = get_run(base_url, "duration=8&green=2&yellow=1&all_red=1&ns_rate=0&ew_rate=1&seed=5")
    frames = run["frames"]
    assert run["seed"] == 5
    assert [f["time"] for f in frames] == list(range(8))
    assert [f["NS"]["color"] for f in frames] == ["green"] * 2 + ["yellow"] + ["red"] * 5
    assert [f["EW"]["color"] for f in frames] == ["red"] * 4 + ["green"] * 2 + ["yellow", "red"]
    assert [f["EW"]["waiting"] for f in frames] == [1, 2, 3, 4, 4, 4, 5, 6]
    assert frames[-1]["EW"] == {
        "color": "red", "arrived": 8, "departed": 2, "waiting": 6,
        "average_wait": 4.0, "longest_queue": 6,
    }
    assert frames[-1]["NS"]["average_wait"] is None


def test_never_sends_two_greens(base_url):
    frames = get_run(base_url, "duration=3600&green=3&yellow=1&all_red=1")["frames"]
    assert len(frames) == 3600
    assert not any(f["NS"]["color"] == f["EW"]["color"] == "green" for f in frames)


def test_returned_seed_repeats_a_random_run(base_url):
    first = get_run(base_url)
    assert len(first["frames"]) == 60
    assert get_run(base_url, f"seed={first['seed']}") == first


@pytest.mark.parametrize(
    "query, name",
    [
        ("duration=0", "duration"), ("duration=3601", "duration"), ("green=0", "green"),
        ("yellow=1.5", "yellow"), ("all_red=", "all_red"), ("ns_rate=2", "ns_rate"),
        ("ew_rate=nan", "ew_rate"), ("seed=abc", "seed"), ("speed=3", "speed"),
    ],
)
def test_invalid_settings_get_a_clear_error(base_url, query, name):
    code, message = get_error(f"{base_url}/api/run?{query}")
    assert code == 400
    assert name in message


@pytest.mark.parametrize("path", ["/nope", "/../web.py", "/static/index.html"])
def test_other_paths_are_not_found(base_url, path):
    assert get_error(base_url + path)[0] == 404


def test_port_in_use_is_a_clear_error(base_url, capsys):
    port = base_url.rsplit(":", 1)[1]
    with pytest.raises(SystemExit):
        main(["--port", port])
    assert f"cannot use port {port}" in capsys.readouterr().err


def test_page_settings_match_the_command_line_defaults():
    fields = re.findall(r'<input name="(\w+)"(?:.*? value="([^"]*)")?', PAGE.read_text(encoding="utf-8"))
    assert {name for name, _ in fields} == set(SETTINGS)
    defaults = vars(build_parser().parse_args([]))
    for name, value in fields:
        if name == "seed":
            assert value == ""  # Blank means random.
        else:
            assert float(value) == defaults[name]
