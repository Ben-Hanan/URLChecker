"""Shared test fixtures.

The autouse network guard enforces the rule in CLAUDE.md that no unit test may reach the real
network: any outbound connection or DNS lookup raises `NetworkAccessError`. Loopback connections
are allowed because the asyncio event loop on Windows builds its internal socket pair over
127.0.0.1; they never leave the machine.
"""

import ipaddress
import socket
from collections.abc import Iterator
from typing import Any, cast

import pytest


class NetworkAccessError(RuntimeError):
    """Raised when a test tries to use the real network."""


def _is_loopback(address: object) -> bool:
    """True if a socket address tuple points at a loopback IP literal (never a hostname)."""
    if not isinstance(address, tuple) or not address:
        return False
    # isinstance() leaves the element type unknown; state it, then narrow the host to str.
    host = cast(tuple[object, ...], address)[0]
    if not isinstance(host, str):
        return False
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@pytest.fixture(autouse=True)
def block_network(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Fail any test that opens a non-loopback connection or resolves a hostname."""
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex

    def guarded_connect(self: socket.socket, address: Any) -> None:
        if not _is_loopback(address):
            raise NetworkAccessError(f"unit tests must not open network connections: {address!r}")
        real_connect(self, address)

    def guarded_connect_ex(self: socket.socket, address: Any) -> int:
        if not _is_loopback(address):
            raise NetworkAccessError(f"unit tests must not open network connections: {address!r}")
        return real_connect_ex(self, address)

    def no_dns(*args: Any, **kwargs: Any) -> Any:
        raise NetworkAccessError(f"unit tests must not resolve hostnames: {args!r}")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
    monkeypatch.setattr(socket, "getaddrinfo", no_dns)
    monkeypatch.setattr(socket, "gethostbyname", no_dns)
    monkeypatch.setattr(socket, "gethostbyname_ex", no_dns)
    yield
