import unittest

from mopidy.testing import DummyServer

from mopidy_mpd import uri_mapper
from mopidy_mpd.dispatcher import MpdDispatcher
from mopidy_mpd.exceptions import MpdAckError


class MpdDispatcherTest(unittest.TestCase):
    def setUp(self):
        self.server = self.enterContext(
            DummyServer(
                config={"mpd": {"password": None, "command_blacklist": ["disabled"]}}
            )
        )
        self.core = self.server.core
        self.dispatcher = MpdDispatcher(
            config=self.server.config,
            core=self.core,
            uri_map=uri_mapper.MpdUriMapper(self.core),
            session=None,
        )

    def test_call_handler_for_unknown_command_raises_exception(self):
        with self.assertRaises(MpdAckError) as cm:
            self.dispatcher._call_handler("an_unknown_command with args")

        assert (
            cm.exception.get_mpd_ack()
            == 'ACK [5@0] {} unknown command "an_unknown_command"'
        )

    def test_handling_unknown_request_yields_error(self):
        result = self.dispatcher.handle_request("an unhandled request")
        assert result[0] == 'ACK [5@0] {} unknown command "an"'

    def test_handling_blacklisted_command(self):
        result = self.dispatcher.handle_request("disabled")
        assert (
            result[0]
            == 'ACK [0@0] {disabled} "disabled" has been disabled in the server'
        )
