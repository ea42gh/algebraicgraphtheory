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
    fixture = FIXTURES["viewer_url"].__wrapped__(NoLocalServer(), request(**{"--viewer-url": "http://localhost:8897/app/"}), None)
    assert next(fixture) == "http://localhost:8897/app"
    with pytest.raises(StopIteration):
        next(fixture)

@pytest.mark.parametrize("url", ["file:///app", "http://host/app?dimension=3", "http://host/app#plot", "app"])
def test_borrowed_server_rejects_ambiguous_urls(url):
    with pytest.raises(ValueError, match="HTTP"):
        next(FIXTURES["viewer_url"].__wrapped__(None, request(**{"--viewer-url": url}), None))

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
    stack=contextlib.ExitStack()
    fixture=FIXTURES['viewer_url'].__wrapped__(SimpleNamespace(mktemp=lambda name:tmp_path),request(),stack)
    assert next(fixture).startswith('http://127.0.0.1:')
    with pytest.raises(StopIteration):next(fixture)
    with pytest.raises(AssertionError,match='backend session cleanup'):
        stack.close()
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
    path.write_text('INFO session cleanup complete\nWARNING button_type is deprecated\nWARNING FIXED_SIZING_MODE\nINFO ExceptionGroup support enabled\nWARNING traceback rendering is deprecated\n',encoding='utf-8')
    FIXTURES['_assert_clean_lifecycle_log'](path)


@pytest.mark.parametrize('message', [
    'ERROR Uncaught exception GET /app/ws?shared_tabs=1 (127.0.0.1)',
    'Traceback (most recent call last):\n    assert self._session is not None\nAssertionError',
])
def test_backend_log_guard_rejects_websocket_teardown_errors(tmp_path, message):
    """A WebSocket teardown failure must fail validation even if UI tests pass."""
    path = tmp_path / 'server.log'
    path.write_text(message, encoding='utf-8')
    with pytest.raises(AssertionError, match='backend session cleanup'):
        FIXTURES['_assert_clean_lifecycle_log'](path)


@pytest.mark.parametrize("endpoint", ["viewer_url", "lifecycle_viewer_url"])
@pytest.mark.parametrize("server_first", [False, True])
@pytest.mark.parametrize("body_fails", [False, True])
def test_owned_server_outlives_playwright_browser(tmp_path, endpoint, server_first, body_fails):
    """R72: every lazily owned endpoint outlives clients on success and failure."""
    import os
    import subprocess
    import sys
    log = tmp_path / 'order.txt'
    (tmp_path / 'conftest.py').write_text(
        'import pytest\n'
        f'from pathlib import Path\nlog = Path({str(log)!r})\n'
        'def record(event):\n    with log.open("a") as stream: stream.write(event + "\\n")\n'
        '@pytest.fixture(scope="session")\ndef browser():\n'
        '    record("browser-start")\n    yield object()\n    record("browser-close")\n',
        encoding='utf-8',
    )
    child = tmp_path / 'child'
    child.mkdir()
    fixtures = Path(__file__).parent / 'browser' / 'conftest.py'
    (child / 'conftest.py').write_text(
        'from contextlib import contextmanager\nimport runpy\n'
        f'fixtures = runpy.run_path({str(fixtures)!r})\n'
        f'from pathlib import Path\nlog = Path({str(log)!r})\n'
        'def record(event):\n    with log.open("a") as stream: stream.write(event + "\\n")\n'
        '@contextmanager\ndef server(directory, **kwargs):\n'
        '    record("server-start")\n    try: yield "http://test/app"\n'
        '    finally: record("server-stop")\n'
        'fixtures["viewer_url"].__wrapped__.__globals__["_owned_viewer_server"] = server\n'
        'def pytest_addoption(parser): parser.addoption("--viewer-url")\n'
        'for name in ["browser", "viewer_url", "lifecycle_viewer_url", "owned_server_stack"]:\n'
        '    if name in fixtures: globals()[name] = fixtures[name]\n', encoding='utf-8',
    )
    arguments = f'{endpoint}, browser' if server_first else f'browser, {endpoint}'
    body = 'assert False, "deliberate body failure"' if body_fails else 'assert browser is not None'
    (child / 'test_order.py').write_text(
        f'def test_client({arguments}): {body}\n', encoding='utf-8',
    )
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', '-q', '--rootdir', str(tmp_path),
         '--confcutdir', str(tmp_path), str(child)],
        cwd=tmp_path, env={**os.environ, 'PYTEST_DISABLE_PLUGIN_AUTOLOAD': '1'},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == (1 if body_fails else 0), result.stdout + result.stderr
    events = log.read_text().splitlines()
    assert events.count('server-start') == events.count('server-stop') == 1
    assert events.index('browser-close') < events.index('server-stop'), events

@pytest.mark.parametrize('kind', ['ordinary', 'group', 'base_group'])
@pytest.mark.parametrize('prefix', ['', '    ', '2026-12-18 ERROR '])
def test_backend_log_guard_rejects_formatted_tracebacks(tmp_path, kind, prefix):
    """R75: real ordinary/grouped tracebacks fail even with indentation/log prefixes."""
    import traceback
    error = ValueError('ordinary failure')
    if kind == 'group': error = ExceptionGroup('independent failures', [error, RuntimeError('second')])
    elif kind == 'base_group': error = BaseExceptionGroup('cancelled cleanup', [error, KeyboardInterrupt('cancel')])
    try:
        raise error
    except BaseException as caught:
        rendered = ''.join(traceback.format_exception(caught))
    path = tmp_path / 'server.log'
    path.write_text(''.join(prefix + line + '\n' for line in rendered.splitlines()), encoding='utf-8')
    with pytest.raises(AssertionError, match='backend session cleanup'):
        FIXTURES['_assert_clean_lifecycle_log'](path)


def test_backend_log_guard_rejects_callback_error_without_a_traceback(tmp_path):
    """R75: a truncated callback-error log is still an unsuccessful backend run."""
    path = tmp_path / 'server.log'
    path.write_text('ERROR Exception in callback functools.partial(...)\n', encoding='utf-8')
    with pytest.raises(AssertionError, match='backend session cleanup'):
        FIXTURES['_assert_clean_lifecycle_log'](path)
