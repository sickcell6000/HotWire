"""On Linux the link-local address must carry the interface index.

Without it the charger role cannot bind its TCP server at all.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("HOTWIRE_CONFIG", str(ROOT / "config" / "hotwire.ini"))

from hotwire.core import address_manager  # noqa: E402

IP_ADDR = """\
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
    inet6 ::1/128 scope host
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500
    link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff
    inet6 2001:db8::5/64 scope global
    inet6 fe80::ff:fe00:1/64 scope link
7: plc0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500
    link/ether 02:00:00:00:00:07 brd ff:ff:ff:ff:ff:ff
    inet6 fe80::ff:fe00:7/64 scope link
"""


def _index(name: str) -> int:
    known = {"eth0": 2, "plc0": 7}
    if name not in known:
        raise OSError(f"no interface with this name: {name}")
    return known[name]


@pytest.fixture
def linux(monkeypatch):
    monkeypatch.setattr(address_manager.os, "name", "posix")
    monkeypatch.setattr(
        address_manager.subprocess, "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 0, IP_ADDR, ""),
    )
    monkeypatch.setattr(
        address_manager.socket, "if_nametoindex", _index, raising=False)

    def build(interface: str):
        real = address_manager.getConfigValue
        monkeypatch.setattr(
            address_manager, "getConfigValue",
            lambda key: interface if key == "eth_interface" else real(key),
        )
        return address_manager.addressManager(isSimulationMode=0)
    return build


@pytest.mark.parametrize("name, address, mac", [
    ("eth0", "fe80::ff:fe00:1%2", "020000000001"),
    ("plc0", "fe80::ff:fe00:7%7", "020000000007"),
])
def test_address_has_the_interface_index(linux, name, address, mac) -> None:
    am = linux(name)
    assert am.getLinkLocalIpv6Address() == address
    assert am.getLinkLocalAddressWithoutScope() == address.split("%")[0]
    assert am.getScopeId() == int(address.split("%")[1])
    assert bytes(am.getLocalMacAddress()).hex() == mac


def test_unknown_index_is_reported_not_raised(monkeypatch, capsys) -> None:
    def missing(_name):
        raise OSError("gone")
    monkeypatch.setattr(
        address_manager.socket, "if_nametoindex", missing, raising=False)
    assert address_manager.addressManager._linux_scope_suffix() == ""  # noqa: SLF001
    assert "no interface index" in capsys.readouterr().out
