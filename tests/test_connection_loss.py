"""Unplugging, or a controller board that leaves state C, ends the session."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("HOTWIRE_CONFIG", str(ROOT / "config" / "hotwire.ini"))

from hotwire.core.hardware_interface import SimulatedHardwareInterface  # noqa: E402
from hotwire.fsm import fsm_evse, fsm_pev  # noqa: E402
from hotwire.plc import real_hardware  # noqa: E402

CURRENT_DEMAND_RES = ('{"msgName": "CurrentDemandRes", "ResponseCode": "OK", '
                      '"EVSEPresentVoltage.Value": "220", '
                      '"EVSEPresentVoltage.Multiplier": "0", '
                      '"EVSEPresentCurrent.Value": "1", '
                      '"EVSEPresentCurrent.Multiplier": "0"}')


class Clock:
    now = 100.0

    def __call__(self) -> float:
        return self.now


class FakeTcp:
    """Neither side needs a network here."""

    def __init__(self, *_a) -> None:
        self.isConnected = False
        self.client_sockets: list = []
        self.connects = self.resets = 0

    def connect(self, *_a) -> None:
        self.connects += 1

    def disconnect(self) -> None:
        self.isConnected = False

    def resetTheConnection(self) -> None:
        self.resets += 1

    def mainfunction(self) -> None:
        pass

    def isRxDataAvailable(self) -> bool:
        return False


@pytest.fixture
def clock(monkeypatch) -> Clock:
    made = Clock()
    monkeypatch.setattr(real_hardware, "monotonic", made, raising=False)
    return made


@pytest.fixture
def hw(monkeypatch, clock):
    """The real interface without a port. ``hw.feed("line", ...)``."""
    monkeypatch.setattr(real_hardware, "_HAS_PYSERIAL", False)
    made = real_hardware.RealHardwareInterface(lambda s: None)
    made.feed = lambda *lines: made._consume_serial(            # noqa: SLF001
        "".join(line + "\n" for line in lines))
    return made


@pytest.fixture
def pev(monkeypatch, hw):
    monkeypatch.setattr(fsm_pev, "pyPlcTcpClientSocket", FakeTcp)
    said: list[str] = []
    made = fsm_pev.fsmPev(
        SimpleNamespace(getLocalMacAsTwelfCharString=lambda: "020000000002",
                        getSeccIp=lambda: "::1", getSeccTcpPort=lambda: 1),
        SimpleNamespace(ApplOk=lambda: None),
        said.append, hw, lambda s, *_a: said.append(s))
    made.said = said
    made.sent = []
    for name in ("_send_power_delivery_req", "_send_current_demand_req"):
        monkeypatch.setattr(made, name,
                            lambda _n=name, **k: made.sent.append((_n, k)))
    monkeypatch.setattr(made, "_decode", lambda *_a: CURRENT_DEMAND_RES)
    hw.setStateC()
    hw.setPowerRelayOn()
    hw.feed("cp_output_state=1", "plugged_in=1")
    made.enterState(fsm_pev.STATE_WAIT_CURRENT_DEMAND_RES)
    return made


def answer(pev) -> None:
    """One CurrentDemandRes arrives."""
    pev.rxData = bytes(20)
    pev.mainfunction()


# ---- what the controller board reports ------------------------------------

def test_boards_without_these_reports_change_nothing(hw, clock) -> None:
    hw.setStateC()
    clock.now += 100
    assert not hw.isUnplugged() and not hw.isStateCLost()


def test_a_board_that_never_saw_a_plug_is_not_believed(hw, clock) -> None:
    hw.feed("plugged_in=0")
    clock.now += 100
    assert not hw.isUnplugged()


def test_unplugged_after_half_a_second(hw, clock) -> None:
    hw.feed("plugged_in=1", "plugged_in=0")
    clock.now += 0.4
    hw.feed("plugged_in=0")                     # repeated, the time runs on
    assert not hw.isUnplugged()
    clock.now += 0.2
    assert hw.isUnplugged()
    hw.feed("plugged_in=1")
    assert not hw.isUnplugged()


def test_one_odd_report_is_ignored(hw, clock) -> None:
    hw.feed("plugged_in=1", "plugged_in=0", "plugged_in=1")
    clock.now += 100
    assert not hw.isUnplugged()


def test_state_c_lost_only_while_requested(hw, clock) -> None:
    hw.setStateC()
    hw.feed("cp_output_state=1")
    clock.now += 100
    assert not hw.isStateCLost()
    hw.feed("cp_output_state=0")
    clock.now += 0.6
    assert hw.isStateCLost()
    hw.setStateB()
    assert not hw.isStateCLost()
    hw.setStateC()                              # an old report does not count
    clock.now += 100
    assert not hw.isStateCLost()


def test_simulation_never_reports_a_loss() -> None:
    sim = SimulatedHardwareInterface(lambda s: None)
    assert sim.isUnplugged() is False and sim.isStateCLost() is False


# ---- vehicle side ----------------------------------------------------------

def test_charging_goes_on_while_all_is_well(pev) -> None:
    for _ in range(5):
        answer(pev)
    assert [n for n, _ in pev.sent] == ["_send_current_demand_req"] * 5


def test_unplugged_vehicle_shuts_down_at_once(pev, hw, clock) -> None:
    hw.feed("plugged_in=0")
    clock.now += 0.6
    pev.mainfunction()
    assert hw.outvalue == 0, "state C and relays are off"
    assert "Unplugged" in pev.said
    assert pev.state == fsm_pev.STATE_SAFE_SHUTDOWN_WAIT_CONTACTORS
    assert pev.sent == []


@pytest.mark.parametrize("state", [
    fsm_pev.STATE_WAIT_SESSION_SETUP_RES, fsm_pev.STATE_WAIT_PRECHARGE_RES,
    fsm_pev.STATE_WAIT_POWER_DELIVERY_RES,
])
def test_unplugged_before_charging(pev, hw, clock, state) -> None:
    pev.enterState(state)
    hw.feed("plugged_in=0")
    clock.now += 0.6
    pev.mainfunction()
    assert hw.outvalue == 0 and "Unplugged" in pev.said


def test_no_new_session_until_plugged_in_again(pev, hw, clock) -> None:
    hw.feed("plugged_in=0")
    clock.now += 0.6
    for _ in range(400):
        pev.mainfunction()
    assert pev.state == fsm_pev.STATE_CONNECTING and pev.Tcp.connects == 0
    hw.feed("plugged_in=1")
    pev.mainfunction()
    assert pev.Tcp.connects == 1


def test_state_c_lost_while_charging_ends_in_order(pev, hw, clock) -> None:
    hw.feed("cp_output_state=0")
    clock.now += 0.6
    pev.mainfunction()
    assert pev.sent == [], "the open request is answered first"
    answer(pev)
    assert pev.sent == [("_send_power_delivery_req", {"on": False})]
    assert pev.state == fsm_pev.STATE_WAIT_POWER_DELIVERY_RES
    pev.mainfunction()                          # waits for the answer, no error
    assert pev.state == fsm_pev.STATE_WAIT_POWER_DELIVERY_RES


def test_state_c_refused_before_charging(pev, hw, clock) -> None:
    pev.enterState(fsm_pev.STATE_WAIT_CABLE_CHECK_RES)
    hw.feed("cp_output_state=0")
    clock.now += 0.6
    pev.mainfunction()
    assert pev.state == fsm_pev.STATE_SAFE_SHUTDOWN_WAIT_CHARGER
    assert not hw.outvalue & real_hardware._OUT_BIT_CP          # noqa: SLF001
    assert pev.sent == []


# ---- charger side ----------------------------------------------------------

@pytest.fixture
def evse(monkeypatch, hw):
    monkeypatch.setattr(fsm_evse, "pyPlcTcpServerSocket", FakeTcp)
    said: list[str] = []
    made = fsm_evse.fsmEvse(
        SimpleNamespace(getLinkLocalIpv6Address=lambda: "::1"),
        said.append, hw, lambda s, *_a: said.append(s))
    made.said = said
    hw.feed("plugged_in=1")
    return made


@pytest.mark.parametrize("state", [
    fsm_evse.STATE_WAIT_SESSION_SETUP, fsm_evse.STATE_WAIT_FLEXIBLE])
def test_unplugged_charger_waits_for_the_next_vehicle(evse, hw, clock, state) -> None:
    evse.enterState(state)
    evse.mainfunction()
    assert evse.state == state
    hw.feed("plugged_in=0")
    clock.now += 0.6
    evse.mainfunction()
    assert evse.state == fsm_evse.STATE_WAIT_APP_HANDSHAKE
    assert evse.Tcp.resets == 1 and any("nplugged" in s for s in evse.said)
    evse.mainfunction()
    assert evse.Tcp.resets == 1, "said and done once"
