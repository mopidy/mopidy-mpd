from collections.abc import Generator

import pytest
from mopidy.models import Ref
from mopidy.testing import DummyBackendProxy, DummyServer

from mopidy_mpd import uri_mapper
from mopidy_mpd.context import MpdContext


@pytest.fixture
def server() -> Generator[DummyServer]:
    with DummyServer() as server:
        yield server


@pytest.fixture
def a_track() -> Ref:
    return Ref.track(uri="dummy:/a", name="a")


@pytest.fixture
def b_track() -> Ref:
    return Ref.track(uri="dummy:/foo/b", name="b")


@pytest.fixture
def backend_to_browse(
    server: DummyServer, a_track: Ref, b_track: Ref
) -> DummyBackendProxy:
    backend = server.backend
    backend.set_browse_result(
        uri="dummy:/",
        refs=[
            a_track,
            Ref.directory(uri="dummy:/foo", name="foo"),
        ],
    )
    backend.set_browse_result(
        uri="dummy:/foo",
        refs=[
            b_track,
        ],
    )
    return backend


@pytest.fixture
def mpd_context(
    server: DummyServer, backend_to_browse: DummyBackendProxy
) -> MpdContext:
    return MpdContext(
        config=None,
        core=server.core,
        uri_map=uri_mapper.MpdUriMapper(server.core),
        dispatcher=None,
        session=None,
    )


class TestMpdContext:
    def test_browse_root(self, mpd_context, a_track):
        results = mpd_context.browse("dummy", recursive=False, lookup=False)

        assert [("/dummy/a", a_track), ("/dummy/foo", None)] == list(results)

    def test_browse_root_recursive(self, mpd_context, a_track, b_track):
        results = mpd_context.browse("dummy", recursive=True, lookup=False)

        assert [
            ("/dummy", None),
            ("/dummy/a", a_track),
            ("/dummy/foo", None),
            ("/dummy/foo/b", b_track),
        ] == list(results)

    @pytest.mark.parametrize(
        "bad_ref",
        [
            Ref.track(uri="dummy:/x"),
            Ref.directory(uri="dummy:/y"),
        ],
    )
    def test_browse_skips_bad_refs(
        self, backend_to_browse, a_track, bad_ref, mpd_context
    ):
        backend_to_browse.set_browse_result(uri="dummy:/", refs=[bad_ref, a_track])

        results = mpd_context.browse("dummy", recursive=False, lookup=False)

        assert [("/dummy/a", a_track)] == list(results)
