"""Pairing must survive lost frames: no side may wait forever."""
from __future__ import annotations

import random
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hotwire.plc import slac
from hotwire.plc.homeplug_frames import HomePlugFrame, build_slac_param_req
from hotwire.plc.l2_transport import PipeL2Transport
from hotwire.plc.slac import ROLE_EVSE, ROLE_PEV, SlacStateMachine

PEV_MAC = bytes.fromhex("001122334455")
EVSE_MAC = bytes.fromhex("AABBCCDDEEFF")
OTHER_MAC = bytes.fromhex("0A0B0C0D0E0F")


class Clock:
    """Stands in for ``time`` in the state machine, so waiting costs nothing."""

    def __init__(self) -> None:
        self.now = 100.0

    def monotonic(self) -> float:
        return self.now


class Lossy:
    """Drops the frames ``drop`` says to drop, on the way out."""

    def __init__(self, inner, drop) -> None:
        self._inner, self._drop = inner, drop

    def send(self, raw: bytes) -> None:
        if not self._drop(HomePlugFrame.from_bytes(raw)):
            self._inner.send(raw)

    def recv(self):
        return self._inner.recv()


class Link:
    def __init__(self, monkeypatch, drop_pev=None, drop_evse=None) -> None:
        self.clock = Clock()
        monkeypatch.setattr(slac, "time", self.clock)
        a, b = PipeL2Transport.pair()
        never = lambda f: False                                 # noqa: E731
        self.log: list[str] = []
        self.pev = SlacStateMachine(
            ROLE_PEV, Lossy(a, drop_pev or never), PEV_MAC, self.log.append)
        self.evse = SlacStateMachine(
            ROLE_EVSE, Lossy(b, drop_evse or never), EVSE_MAC, self.log.append)

    def step(self) -> None:
        self.pev.tick()
        self.evse.tick()
        self.clock.now += 0.03

    def run(self, seconds: float) -> bool:
        end = self.clock.now + seconds
        while self.clock.now < end:
            self.step()
            if self.pev.is_paired() and self.evse.is_paired():
                return self.pev.nmk == self.evse.nmk
        return False


def first(n: int, test):
    """Drop rule: lose the first ``n`` frames for which ``test`` holds."""
    left = [n]

    def drop(frame) -> bool:
        if left[0] and frame is not None and test(frame):
            left[0] -= 1
            return True
        return False
    return drop


# Each answer or request lost once, twice, and more often than it is resent.
@pytest.mark.parametrize("count", [1, 2, 4])
@pytest.mark.parametrize("side, name", [
    ("pev", "is_slac_param_req"),
    ("pev", "is_start_atten_char_ind"),
    ("pev", "is_mnbc_sound_ind"),
    ("pev", "is_atten_char_rsp"),
    ("pev", "is_slac_match_req"),
    ("evse", "is_slac_param_cnf"),
    ("evse", "is_atten_char_ind"),
    ("evse", "is_slac_match_cnf"),
])
def test_recovers_from_a_lost_frame(monkeypatch, side, name, count) -> None:
    rule = first(count, lambda f: getattr(f, name)())
    link = Link(monkeypatch, **{f"drop_{side}": rule})
    assert link.run(30.0), "\n".join(link.log[-20:])


def test_random_loss(monkeypatch) -> None:
    """20 % loss in both directions, 200 different runs."""
    worst = 0.0
    for seed in range(200):
        rng = random.Random(seed)
        lose = lambda f: rng.random() < 0.2                     # noqa: E731
        link = Link(monkeypatch, drop_pev=lose, drop_evse=lose)
        start = link.clock.now
        assert link.run(60.0), f"seed {seed}\n" + "\n".join(link.log[-20:])
        worst = max(worst, link.clock.now - start)
    print(f"slowest pairing: {worst:.1f} s")


def test_good_link_sends_nothing_twice(monkeypatch) -> None:
    link = Link(monkeypatch)
    assert link.run(3.0)
    assert not [s for s in link.log if "repeat" in s or "new pairing" in s]
    assert link.evse._sounds_received == 10                     # noqa: SLF001


def test_short_round_is_answered_after_the_time_limit(monkeypatch) -> None:
    link = Link(monkeypatch, drop_pev=first(3, lambda f: f.is_mnbc_sound_ind()))
    assert link.run(3.0)
    assert any("only 7/10 sounds" in s for s in link.log)


def _param_req(mac: bytes) -> bytes:
    return build_slac_param_req(mac, b"\x01" * 8).to_bytes()


def test_other_vehicle_cannot_break_a_round(monkeypatch) -> None:
    link = Link(monkeypatch)
    while link.evse.state != slac.SLAC_WAIT_SOUNDS:
        link.step()
    run_id = link.evse.run_id
    link.pev.transport._inner.send(_param_req(OTHER_MAC))       # noqa: SLF001
    link.step()
    assert link.evse.peer_mac == PEV_MAC and link.evse.run_id == run_id
    assert link.run(5.0)


def test_same_vehicle_can_pair_again(monkeypatch) -> None:
    link = Link(monkeypatch)
    assert link.run(3.0)
    link.pev._restart_pev("plugged in again")                   # noqa: SLF001
    assert not link.pev.is_paired()
    assert link.run(5.0)


def test_abandoned_round_is_dropped(monkeypatch) -> None:
    link = Link(monkeypatch)
    link.pev.transport._inner.send(_param_req(OTHER_MAC))       # noqa: SLF001
    for _ in range(2):
        link.evse.tick()
    assert link.evse.state == slac.SLAC_WAIT_SOUNDS
    link.clock.now += 10.1
    link.evse.tick()
    assert link.evse.state == slac.SLAC_WAIT_PARAM_REQ
    assert link.run(5.0)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
