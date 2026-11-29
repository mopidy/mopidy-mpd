import unittest
from unittest import mock

from mopidy.testing import DummyBackend, DummyServer

from mopidy_mpd import session, uri_mapper


class MockConnection(mock.Mock):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.host = mock.sentinel.host
        self.port = mock.sentinel.port
        self.response = []

    def queue_send(self, data):
        data = data.decode()
        lines = (line for line in data.split("\n") if line)
        self.response.extend(lines)


class BaseTestCase(unittest.TestCase):
    backend_class: type[DummyBackend] = DummyBackend
    enable_mixer = True

    def get_config(self):
        return {
            "mpd": {
                "command_blacklist": [],
                "default_playlist_scheme": "dummy",
                "password": None,
            },
        }

    def setUp(self):
        self.server = self.enterContext(
            DummyServer(
                config=self.get_config(),
                backend=self.backend_class,
                mixer=self.enable_mixer,
            )
        )
        self.backend = self.server.backend
        self.core = self.server.core

        self.connection = MockConnection()
        self.session = session.MpdSession(
            config=self.server.config,
            core=self.core,
            uri_map=uri_mapper.MpdUriMapper(self.core),
            connection=self.connection,
        )
        self.dispatcher = self.session.dispatcher
        self.context = self.dispatcher.context

    def send_request(self, request):
        self.connection.response = []
        request = f"{request}\n".encode()
        self.session.on_receive({"received": request})
        return self.connection.response

    def assertNoResponse(self):  # noqa: N802
        assert self.connection.response == []

    def assertInResponse(self, value):  # noqa: N802
        assert value in self.connection.response, (
            f"Did not find {value!r} in {self.connection.response!r}"
        )

    def assertOnceInResponse(self, value):  # noqa: N802
        matched = len([r for r in self.connection.response if r == value])
        assert matched == 1, (
            f"Expected to find {value!r} once in {self.connection.response!r}"
        )

    def assertNotInResponse(self, value):  # noqa: N802
        assert value not in self.connection.response, (
            f"Found {value!r} in {self.connection.response!r}"
        )

    def assertEqualResponse(self, value):  # noqa: N802
        assert len(self.connection.response) == 1
        assert value == self.connection.response[0]

    def assertResponseLength(self, value):  # noqa: N802
        assert value == len(self.connection.response)
