import socket
from unittest import mock

import pytest

from mopidy_mpd import network


@pytest.mark.parametrize(
    ("fdnames", "expected_fds"),
    [
        (None, []),
        ("", []),
        ("http", []),
        ("mpd", [3]),
        ("http:mpd", [4]),
        ("mpd:http:mpd", [3, 5]),
    ],
)
def test_get_systemd_sockets(monkeypatch, fdnames, expected_fds):
    if fdnames is None:
        monkeypatch.delenv("LISTEN_FDNAMES", raising=False)
    else:
        monkeypatch.setenv("LISTEN_FDNAMES", fdnames)

    with mock.patch("socket.socket", autospec=True) as socket_mock:
        sockets = network.get_systemd_sockets()

    assert len(sockets) == len(expected_fds)
    assert socket_mock.call_args_list == [mock.call(fileno=fd) for fd in expected_fds]


def test_systemd_sockets_are_non_blocking(monkeypatch):
    monkeypatch.setenv("LISTEN_FDNAMES", "mpd")
    with socket.create_server(("127.0.0.1", 0)) as server:
        monkeypatch.setattr(network, "SYSTEMD_FIRST_FD", server.fileno())

        [sock] = network.get_systemd_sockets()

        assert sock.getsockname() == server.getsockname()
        assert not sock.getblocking()
        sock.detach()
