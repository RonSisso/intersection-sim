"""Tests for the command line."""

import subprocess
import sys

import pytest

from intersection.cli import main


def test_prints_each_second_then_the_summary(capsys):
    main("--duration 8 --green 2 --yellow 1 --all-red 1 --ns-rate 0 --ew-rate 1 --seed 5".split())
    assert capsys.readouterr().out == """\
Seed: 5

 time  NS     queue    EW     queue
    0  green      0    red        1
    1  green      0    red        2
    2  yellow     0    red        3
    3  red        0    red        4
    4  red        0    green      4
    5  red        0    green      4
    6  red        0    yellow     5
    7  red        0    red        6

Summary after 8 seconds
     arrived  departed  waiting  avg wait  longest queue
NS         0         0        0         -              0
EW         8         2        6      4.0s              6
"""


def test_printed_seed_repeats_a_random_run(capsys):
    main([])
    first = capsys.readouterr().out
    seed = first.splitlines()[0].removeprefix("Seed: ")
    main(["--seed", seed])
    assert capsys.readouterr().out == first


def test_ctrl_c_still_prints_the_summary(capsys, monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr("intersection.cli.time.sleep", interrupt)
    main(["--duration", "50"])
    out = capsys.readouterr().out
    assert "Stopped early." in out
    assert "Summary after 1 seconds" in out


@pytest.mark.parametrize(
    "option, value",
    [
        ("--duration", "0"), ("--delay", "-1"), ("--delay", "nan"),
        ("--green", "0"), ("--yellow", "0"), ("--all-red", "0"), ("--green", "2.5"),
        ("--ns-rate", "1.5"), ("--ew-rate", "-0.1"), ("--ew-rate", "lots"),
    ],
)
def test_invalid_options_exit_with_an_error(option, value, capsys):
    with pytest.raises(SystemExit) as exit_info:
        main([f"{option}={value}"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert option.strip("-").replace("-", "_") in captured.err.replace("-", "_")


def test_closed_pipe_stops_quietly():
    command = [sys.executable, "-m", "intersection", "--duration", "100000"]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
        assert process.stdout.readline().startswith("Seed: ")
        process.stdout.close()
        assert process.stderr.read() == ""
    assert process.returncode == 0
