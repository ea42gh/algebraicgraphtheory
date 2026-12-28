"""Keep optional real-browser checks explicit and out of normal course execution."""
import pytest
def pytest_addoption(parser):
    parser.addoption("--browser-shard", help="Stable one-browser shard INDEX/TOTAL, e.g. 0/2")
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



@pytest.fixture
def multifield_camera_reference():
    """Independently project a requested up vector onto the view-normal plane in Plotly camera coordinates."""
    from math import sqrt
    eye=dict(x=11.,y=2.,z=3.)
    center=dict(x=.5,y=.4,z=1.3)
    requested=(0.,1.,1.)
    direction=[eye[key]-center[key] for key in 'xyz']
    coefficient=sum(a*b for a,b in zip(requested,direction))/sum(value*value for value in direction)
    projected=[a-coefficient*b for a,b in zip(requested,direction)]
    length=sqrt(sum(value*value for value in projected))
    up=dict(zip('xyz',(value/length for value in projected)))
    return dict(native=dict(eye=eye,center=center,up=up,projection=dict(type='orthographic')),revision='r4')
