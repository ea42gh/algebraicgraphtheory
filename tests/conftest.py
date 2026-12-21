"""Keep optional real-browser checks explicit and out of normal course execution."""
import pytest
def pytest_addoption(parser):
    parser.addoption("--ui", action="store_true", help="Run the installed-browser viewer workflows")
    parser.addoption("--viewer-url", help="Use an existing Panel app server; its lifecycle remains caller-owned")
    parser.addoption("--native-gpu", action="store_true", help="Use the browser GPU backend instead of forcing SwiftShader")


def pytest_ignore_collect(collection_path, config):
    return collection_path.name == "browser" and not config.getoption("--ui")



@pytest.fixture
def camera_snapshot_assertion():
    """Share the pure native-camera comparison without importing optional UI modules."""
    def compare(actual, expected):
        for component in ('eye', 'center', 'up'):
            assert actual['native'][component] == pytest.approx(expected['native'][component], rel=0, abs=1e-6), component
        assert actual['native']['projection'] == expected['native']['projection'], 'projection'
        assert actual['revision'] == expected['revision'], 'revision'
    return compare
