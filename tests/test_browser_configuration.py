"""Deployed browser checks must preserve caller-owned servers and launch options."""
from pathlib import Path
from types import SimpleNamespace
import runpy
import pytest

FIXTURES = runpy.run_path(str(Path(__file__).parent / "browser" / "conftest.py"))

def request(**options):
    return SimpleNamespace(config=SimpleNamespace(getoption=lambda name: options.get(name)))

def test_borrowed_server_does_not_allocate_or_stop_local_server():
    class NoLocalServer:
        def mktemp(self, name):
            pytest.fail("borrowed server must not allocate a local server")
    fixture = FIXTURES["viewer_url"].__wrapped__(NoLocalServer(), request(**{"--viewer-url": "http://localhost:8897/app/"}))
    assert next(fixture) == "http://localhost:8897/app"
    with pytest.raises(StopIteration):
        next(fixture)

@pytest.mark.parametrize("url", ["file:///app", "http://host/app?dimension=3", "http://host/app#plot", "app"])
def test_borrowed_server_rejects_ambiguous_urls(url):
    with pytest.raises(ValueError, match="HTTP"):
        next(FIXTURES["viewer_url"].__wrapped__(None, request(**{"--viewer-url": url})))

def test_native_gpu_preserves_caller_launch_options():
    original = {"args": ["--window-size=1440,1100"], "slow_mo": 10}
    result = FIXTURES["browser_type_launch_args"].__wrapped__(original, "chromium", request(**{"--native-gpu": True}))
    assert result == {"args": ["--window-size=1440,1100", "--enable-webgl"], "slow_mo": 10}
    assert original["args"] == ["--window-size=1440,1100"]

def test_other_engines_do_not_receive_chromium_gpu_flags():
    original = {"args": []}
    assert FIXTURES["browser_type_launch_args"].__wrapped__(original, "webkit", request()) is original

def test_default_chromium_keeps_reproducible_software_backend():
    result = FIXTURES["browser_type_launch_args"].__wrapped__({}, "chromium", request())
    assert "--use-angle=swiftshader" in result["args"]
