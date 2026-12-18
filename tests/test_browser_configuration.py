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


@pytest.mark.parametrize('resource',['gui','renderer','cleanup_victim','palette'])
def test_session_cleanup_callbacks_survive_cleared_application_globals(resource):
    """R57: Bokeh may discard script globals before calling session cleanup."""
    import ast
    source=(Path(__file__).parent/'browser'/'app.py').read_text(encoding='utf-8')
    tree=ast.parse(source)
    calls=[]
    owner=SimpleNamespace(close=lambda:calls.append('closed'))
    class Registry(dict):
        def unregister(self,name):
            calls.append(name);self.pop(name)
    registry=Registry(owned=True,caller=True)
    old_owner=SimpleNamespace(close=lambda:calls.append('old owner'))
    renderer_owners={'renderer':old_owner}
    namespace={'gui':owner,'renderer':old_owner,'renderer_owners':renderer_owners,'cleanup_victim':{'gui':owner},
               'colormaps':registry,'runtime_name':'owned'}
    if resource=='palette':
        function=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='remove_runtime_palette')
        exec(compile(ast.Module(body=[function],type_ignores=[]),'app.py','exec'),namespace)
    identifier='remove_runtime_palette' if resource=='palette' else resource
    callback=next(n.args[0] for n in ast.walk(tree)
                  if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                  and n.func.attr=='on_session_destroyed' and n.args
                  and isinstance(n.args[0],ast.Lambda)
                  and any(isinstance(v,ast.Name) and (v.id==identifier or (resource=='renderer' and v.id=='renderer_owners')) for v in ast.walk(n.args[0])))
    function=eval(compile(ast.Expression(callback),'app.py','eval'),namespace)
    renderer_owners['renderer']=owner
    namespace['renderer']=owner
    namespace.clear()
    function(None)
    assert calls==(['owned'] if resource=='palette' else ['closed'])
    assert registry.get('caller') is True


def test_owned_browser_server_teardown_rejects_lifecycle_errors(tmp_path,monkeypatch):
    """R57: a green browser page cannot hide a failed backend cleanup callback."""
    import contextlib
    globals_=FIXTURES['viewer_url'].__wrapped__.__globals__
    processes=[]
    class Process:
        def __init__(self,*args,**kwargs):
            kwargs['stdout'].write("WARNING DocumentLifecycleHandler on_session_destroyed callback failed: name 'gui' is not defined\n")
            kwargs['stdout'].flush();self.stopped=False;processes.append(self)
        def poll(self):return None
        def terminate(self):self.stopped=True
        def wait(self,timeout):return 0
    monkeypatch.setattr(globals_['subprocess'],'Popen',Process)
    monkeypatch.setattr(globals_['socket'],'create_connection',lambda *args,**kwargs:contextlib.nullcontext())
    monkeypatch.chdir(tmp_path)
    fixture=FIXTURES['viewer_url'].__wrapped__(SimpleNamespace(mktemp=lambda name:tmp_path),request())
    assert next(fixture).startswith('http://127.0.0.1:')
    with pytest.raises(AssertionError,match='backend session cleanup'):
        next(fixture)
    assert processes[0].stopped
    assert (tmp_path/'build/browser-server.log').exists()


@pytest.mark.parametrize('line',[
    'WARNING DocumentLifecycleHandler on_session_destroyed callback failed: RuntimeError',
    'ERROR Error running session_destroyed callback',
    'WARNING session cleanup failed',
    'Error running application handler: ValueError',
])
def test_backend_lifecycle_log_guard_detects_failures(tmp_path,line):
    """R57: detect backend lifecycle failure variants without filtering their cause."""
    path=tmp_path/'server.log';path.write_text(line,encoding='utf-8')
    with pytest.raises(AssertionError,match='backend session cleanup'):
        FIXTURES['_assert_clean_lifecycle_log'](path)


def test_backend_lifecycle_log_guard_accepts_informational_and_deprecation_messages(tmp_path):
    """R57: ordinary framework warnings are not session cleanup failures."""
    path=tmp_path/'server.log'
    path.write_text('INFO session cleanup complete\nWARNING button_type is deprecated\nWARNING FIXED_SIZING_MODE\n',encoding='utf-8')
    FIXTURES['_assert_clean_lifecycle_log'](path)
