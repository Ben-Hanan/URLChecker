"""The test-suite network guard itself must work, or every "no real network" promise is hollow."""

import socket

import pytest

from tests.conftest import NetworkAccessError

# 203.0.113.0/24 is TEST-NET-3 (RFC 5737): reserved for documentation, never routed.
UNROUTABLE = ("203.0.113.10", 80)


def test_outbound_connect_is_blocked() -> None:
    with socket.socket() as sock, pytest.raises(NetworkAccessError):
        sock.connect(UNROUTABLE)


def test_outbound_connect_ex_is_blocked() -> None:
    with socket.socket() as sock, pytest.raises(NetworkAccessError):
        sock.connect_ex(UNROUTABLE)


def test_create_connection_is_blocked() -> None:
    # create_connection resolves the address first, so the DNS guard catches it.
    with pytest.raises(NetworkAccessError):
        socket.create_connection(UNROUTABLE, timeout=0.1)


def test_getaddrinfo_is_blocked() -> None:
    with pytest.raises(NetworkAccessError):
        socket.getaddrinfo("example.com", 443)


def test_gethostbyname_is_blocked() -> None:
    with pytest.raises(NetworkAccessError):
        socket.gethostbyname("example.com")


def test_hostname_that_looks_like_loopback_is_still_blocked() -> None:
    # Only loopback IP *literals* are allowed; "localhost" would need DNS and is refused.
    with socket.socket() as sock, pytest.raises(NetworkAccessError):
        sock.connect(("localhost", 80))
