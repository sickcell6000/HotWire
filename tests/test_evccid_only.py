"""``evse_stop_after_evccid``: read the ID, refuse the session, start over."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("HOTWIRE_CONFIG", str(ROOT / "config" / "hotwire.ini"))

from hotwire.core import config  # noqa: E402

PORT = 57391


@pytest.fixture
def ini(tmp_path) -> Path:
    text = (ROOT / "config" / "hotwire.ini").read_text(encoding="utf-8")
    path = tmp_path / "hotwire.ini"
    path.write_text(
        text.replace("tcp_port_alternative = 57122",
                     f"tcp_port_alternative = {PORT}"),
        encoding="utf-8",
    )
    return path


def _start(script: str, ini: Path, log: Path, *args: str) -> subprocess.Popen:
    env = {**os.environ, "HOTWIRE_CONFIG": str(ini), "PYTHONUNBUFFERED": "1"}
    with log.open("w", encoding="utf-8") as out:
        return subprocess.Popen(
            [sys.executable, str(ROOT / "scripts" / script), *args],
            stdout=out, stderr=subprocess.STDOUT, env=env,
        )


def _wait(log: Path, text: str, count: int = 1, limit: float = 45.0) -> str:
    # Generous: every message starts the EXI codec, up to 1 s on a busy PC.
    end = time.monotonic() + limit
    while time.monotonic() < end:
        seen = log.read_text(encoding="utf-8", errors="replace")
        if seen.count(text) >= count:
            return seen
        time.sleep(0.1)
    raise AssertionError(f"{text!r} x{count} not in {log.name}:\n{seen[-3000:]}")


def _stop(p: subprocess.Popen) -> None:
    p.terminate()
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()


def test_two_vehicles_are_read_and_refused(ini, tmp_path) -> None:
    evse_log = tmp_path / "evse.log"
    evse = _start("run_evse.py", ini, evse_log, "--evccid-only")
    try:
        _wait(evse_log, "Waiting for AppHandshake")
        time.sleep(1.0)                 # the server binds in its first cycles
        for n in (1, 2):
            pev_log = tmp_path / f"pev{n}.log"
            pev = _start("run_pev.py", ini, pev_log)
            try:
                _wait(evse_log, "Captured EVCCID = ", n)
                seen = _wait(pev_log, "Bad ResponseCode FAILED")
            finally:
                _stop(pev)
            assert "ServiceDiscoveryReq" not in seen
            assert "PreCharge" not in seen
            _wait(evse_log, "Reinitializing fsmEvse", n)
        said = evse_log.read_text(encoding="utf-8")
    finally:
        _stop(evse)
    assert said.count("refusing the session") == 2
    assert "entering state 2:" not in said and "entering state 4:" not in said


def test_off_by_default_and_with_older_ini_files() -> None:
    config.load(ROOT / "config" / "hotwire.ini")
    assert config.getOptionalBool("evse_stop_after_evccid", False) is False
    assert config.getOptionalBool("no_such_key", False) is False
    assert config.getOptionalBool("no_such_key", True) is True


def test_malformed_value_does_not_pass_silently(ini) -> None:
    before = config._config_path                                # noqa: SLF001
    ini.write_text("[general]\nevse_stop_after_evccid = maybe\n", encoding="utf-8")
    try:
        config.load(ini)
        with pytest.raises(SystemExit):
            config.getOptionalBool("evse_stop_after_evccid", False)
    finally:
        config.load(before or ROOT / "config" / "hotwire.ini")
