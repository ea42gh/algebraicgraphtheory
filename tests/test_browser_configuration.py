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
    import io
    globals_=FIXTURES['viewer_url'].__wrapped__.__globals__
    processes=[]
    class Process:
        def __init__(self,*args,**kwargs):
            kwargs['stdout'].write("WARNING DocumentLifecycleHandler on_session_destroyed callback failed: name 'gui' is not defined\n")
            kwargs['stdout'].flush();self.stopped=False;self.stdin=io.StringIO();processes.append(self)
        def poll(self):return None
        def terminate(self):self.stopped=True
        def wait(self,timeout):self.stopped=True;return 0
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
    path.write_text('INFO session cleanup complete\nWARNING button_type is deprecated\nWARNING FIXED_SIZING_MODE\nINFO ExceptionGroup support enabled\nWARNING traceback rendering is deprecated\nWARNING:transport:retrying a normal close\nINFO:server:Future support enabled\n',encoding='utf-8')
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

@pytest.mark.parametrize('outcome', ['timeout', 'abnormal', 'early_exit', 'early_exit_zero', 'timeout_and_log'])
@pytest.mark.parametrize('body_fails', [False, True])
def test_owned_server_shutdown_failures_are_reported_after_reaping(tmp_path, monkeypatch, outcome, body_fails):
    """R76: killing a hung server or losing its process cannot produce a green run."""
    import contextlib
    import io
    globals_ = FIXTURES['_owned_viewer_server'].__wrapped__.__globals__
    processes = []
    class Process:
        def __init__(self, *args, **kwargs):
            self.stdin = io.StringIO()
            self.killed = self.reaped = False
            self.polls = 0
            kwargs['stdout'].write('ERROR Exception in callback controlled fault\n' if outcome == 'timeout_and_log' else 'INFO controlled server\n')
            kwargs['stdout'].flush()
            processes.append(self)
        def poll(self):
            self.polls += 1
            if outcome.startswith('early_exit') and self.polls > 1:
                return 0 if outcome == 'early_exit_zero' else 7
            return None
        def terminate(self): pass
        def kill(self): self.killed = True
        def wait(self, timeout=None):
            if outcome.startswith('timeout') and not self.killed:
                raise globals_['subprocess'].TimeoutExpired('controlled server', timeout)
            self.reaped = True
            return -9 if self.killed else (0 if outcome == 'early_exit_zero' else 7)
    monkeypatch.setattr(globals_['subprocess'], 'Popen', Process)
    monkeypatch.setattr(globals_['socket'], 'create_connection', lambda *args, **kwargs: contextlib.nullcontext())
    monkeypatch.chdir(tmp_path)
    body = ValueError('caller body failure')
    def leaves(error):
        if isinstance(error, BaseExceptionGroup): return [leaf for child in error.exceptions for leaf in leaves(child)]
        return [error]
    with pytest.raises(BaseException) as result:
        with FIXTURES['_owned_viewer_server'](tmp_path):
            if body_fails: raise body
    errors = leaves(result.value)
    expected = TimeoutError if outcome.startswith('timeout') else RuntimeError
    assert any(isinstance(error, expected) for error in errors), errors
    if body_fails: assert body in errors
    if outcome == 'timeout_and_log': assert any(isinstance(error, AssertionError) for error in errors)
    assert processes[0].reaped and processes[0].stdin.closed
    assert processes[0].killed == outcome.startswith('timeout')
    assert (tmp_path / 'build/browser-server.log').exists()
    archives = list((tmp_path / 'build/browser-server-logs').glob('*.log'))
    assert len(archives) == 1 and 'controlled' in archives[0].read_text()


def test_owned_server_shutdown_requests_cleanup_and_preserves_each_log(tmp_path, monkeypatch):
    """R76: normal shutdown uses its pipe and one server cannot overwrite another's evidence."""
    import contextlib
    import io
    globals_ = FIXTURES['_owned_viewer_server'].__wrapped__.__globals__
    processes = []
    class Pipe(io.StringIO):
        def close(self): self.command = self.getvalue(); super().close()
    class Process:
        def __init__(self, *args, **kwargs):
            self.stdin = Pipe(); self.reaped = False; processes.append(self)
            kwargs['stdout'].write('INFO ' + Path(kwargs['stdout'].name).parent.parent.name + '\n')
            kwargs['stdout'].flush()
        def poll(self): return None
        def wait(self, timeout=None): self.reaped = True; return 0
        def kill(self): pytest.fail('A healthy server must not be killed')
        def terminate(self): pytest.fail('Normal shutdown must await server cleanup')
    monkeypatch.setattr(globals_['subprocess'], 'Popen', Process)
    monkeypatch.setattr(globals_['socket'], 'create_connection', lambda *args, **kwargs: contextlib.nullcontext())
    monkeypatch.chdir(tmp_path)
    for name in ['main', 'lifecycle']:
        directory = tmp_path / name / 'server'; directory.mkdir(parents=True)
        with FIXTURES['_owned_viewer_server'](directory): pass
    assert all(process.reaped and process.stdin.closed and process.stdin.command == 'stop\n' for process in processes)
    archives = list((tmp_path / 'build/browser-server-logs').glob('server-*.log'))
    assert len(archives) == 2
    assert {archive.read_text() for archive in archives} == {'INFO main\n', 'INFO lifecycle\n'}


@pytest.mark.parametrize('modern', [False, True])
def test_owned_server_disconnect_barrier_precedes_public_stop(monkeypatch, modern):
    """R76: shutdown waits for every peer callback before detaching Bokeh sessions."""
    import asyncio
    shutdown = runpy.run_path(str(Path(__file__).parent / 'browser/server.py'))['shutdown_server']
    calls = []
    active = True
    def sessions():
        calls.append('connections')
        return [SimpleNamespace(connection_count=0), SimpleNamespace(connection_count=int(active))]
    async def peer_close(delay):
        nonlocal active
        calls.append('peer-close'); active = False
    server = SimpleNamespace(get_sessions=sessions, unlisten=lambda: calls.append('unlisten'),
                             stop=lambda: calls.append('stop'))
    if modern:
        async def stop_async(): calls.extend(['stop-begin', 'stop-complete'])
        server.stop_async = stop_async
    monkeypatch.setattr(shutdown.__globals__['asyncio'], 'sleep', peer_close)
    asyncio.run(shutdown(server))
    assert calls == ['connections', 'peer-close', 'connections', 'unlisten', *(['stop-begin', 'stop-complete'] if modern else ['stop'])]


def test_owned_server_disconnect_timeout_does_not_detach_live_sessions():
    """R76: an unclosed peer is a timeout, never a successful forced disconnection."""
    import asyncio
    shutdown = runpy.run_path(str(Path(__file__).parent / 'browser/server.py'))['shutdown_server']
    server = SimpleNamespace(get_sessions=lambda: [SimpleNamespace(connection_count=1)],
                             unlisten=lambda: pytest.fail('Do not detach a live peer'),
                             stop=lambda: pytest.fail('Do not detach a live session'))
    with pytest.raises(TimeoutError, match='did not disconnect'):
        asyncio.run(shutdown(server, timeout=0))


@pytest.mark.parametrize('modern', [False, True])
@pytest.mark.parametrize('error_type', [ValueError, KeyboardInterrupt])
def test_owned_server_public_stop_failure_is_preserved(modern, error_type):
    """R76: failures of either supported stop API remain observable."""
    import asyncio
    shutdown = runpy.run_path(str(Path(__file__).parent / 'browser/server.py'))['shutdown_server']
    original = error_type('stop failed')
    def fail(): raise original
    server = SimpleNamespace(get_sessions=lambda: [], unlisten=lambda: None, stop=fail)
    if modern:
        async def stop_async(): raise original
        server.stop_async = stop_async
    with pytest.raises(error_type) as result: asyncio.run(shutdown(server))
    assert result.value is original



def test_owned_server_pipe_failure_preserves_cancellation_and_log_errors(tmp_path, monkeypatch):
    """R76: a broken shutdown pipe cannot skip reaping, logs or the caller's interruption."""
    import contextlib
    import io
    globals_ = FIXTURES['_owned_viewer_server'].__wrapped__.__globals__
    processes = []
    class Pipe(io.StringIO):
        def write(self, text): raise BrokenPipeError('shutdown pipe broke')
    class Process:
        def __init__(self, *args, **kwargs):
            self.stdin = Pipe(); self.reaped = False; processes.append(self)
            kwargs['stdout'].write('ERROR Exception in callback controlled fault\n'); kwargs['stdout'].flush()
        def poll(self): return None
        def wait(self, timeout=None): self.reaped = True; return 7
        def kill(self): pytest.fail('A reaped process needs no kill')
    monkeypatch.setattr(globals_['subprocess'], 'Popen', Process)
    monkeypatch.setattr(globals_['socket'], 'create_connection', lambda *args, **kwargs: contextlib.nullcontext())
    monkeypatch.chdir(tmp_path)
    original = KeyboardInterrupt('caller interrupted')
    with pytest.raises(BaseExceptionGroup) as result:
        with FIXTURES['_owned_viewer_server'](tmp_path): raise original
    assert original in result.value.exceptions
    assert any(isinstance(error, BrokenPipeError) for error in result.value.exceptions)
    assert any(isinstance(error, RuntimeError) for error in result.value.exceptions)
    assert any(isinstance(error, AssertionError) for error in result.value.exceptions)
    assert processes[0].reaped and processes[0].stdin.closed
    assert list((tmp_path / 'build/browser-server-logs').glob('*.log'))

@pytest.mark.parametrize('error_type', [KeyboardInterrupt, OSError])
@pytest.mark.parametrize('body_fails', [False, True])
@pytest.mark.parametrize('log_fails', [False, True])
def test_owned_server_interrupted_wait_reaps_before_reporting(tmp_path, monkeypatch, error_type, body_fails, log_fails):
    """R77: every failed wait attempts bounded kill/reap before preserving all errors."""
    import contextlib
    import io
    globals_ = FIXTURES['_owned_viewer_server'].__wrapped__.__globals__
    processes = []
    original = error_type('initial wait failed')
    body = ValueError('caller body failed')
    class Process:
        def __init__(self, *args, **kwargs):
            self.stdin = io.StringIO(); self.waits = []; self.killed = self.reaped = False
            kwargs['stdout'].write('ERROR Exception in callback controlled fault\n' if log_fails else 'INFO controlled server\n')
            kwargs['stdout'].flush(); processes.append(self)
        def poll(self): return None
        def wait(self, timeout=None):
            self.waits.append(timeout)
            if len(self.waits) == 1: raise original
            self.reaped = True; return -9
        def kill(self): self.killed = True
    monkeypatch.setattr(globals_['subprocess'], 'Popen', Process)
    monkeypatch.setattr(globals_['socket'], 'create_connection', lambda *args, **kwargs: contextlib.nullcontext())
    monkeypatch.chdir(tmp_path)
    def leaves(error):
        if isinstance(error, BaseExceptionGroup): return [leaf for child in error.exceptions for leaf in leaves(child)]
        return [error]
    with pytest.raises(BaseException) as result:
        with FIXTURES['_owned_viewer_server'](tmp_path):
            if body_fails: raise body
    errors = leaves(result.value)
    assert original in errors
    if body_fails: assert body in errors
    if log_fails: assert any(isinstance(error, AssertionError) for error in errors)
    assert processes[0].killed and processes[0].reaped
    assert processes[0].waits == [10, 10] and processes[0].stdin.closed
    assert list((tmp_path / 'build/browser-server-logs').glob('*.log'))

@pytest.mark.parametrize('kind', ['future', 'task', 'pending_task'])
@pytest.mark.parametrize('prefix', ['', 'ERROR:asyncio:'])
def test_backend_log_guard_rejects_actual_async_diagnostics(tmp_path, kind, prefix):
    """R80: real asyncio diagnostics are errors even when no traceback is attached."""
    import asyncio
    import gc
    import io
    import logging
    buffer = io.StringIO(); logger = logging.getLogger('asyncio')
    previous = logger.handlers, logger.propagate, logger.level
    logger.handlers = [logging.StreamHandler(buffer)]; logger.propagate = False; logger.setLevel(logging.ERROR)
    loop = asyncio.new_event_loop()
    try:
        if kind == 'future':
            future = loop.create_future(); future.set_exception(RuntimeError('unobserved future')); del future
        elif kind == 'task':
            async def fail(): raise RuntimeError('unobserved task')
            task = loop.create_task(fail()); loop.run_until_complete(asyncio.sleep(0)); del task
        else:
            async def wait_forever(): await asyncio.Future()
            task = loop.create_task(wait_forever()); loop.run_until_complete(asyncio.sleep(0)); del task
        gc.collect()
    finally:
        loop.close(); logger.handlers, logger.propagate, logger.level = previous
    text = buffer.getvalue()
    assert text and ('never retrieved' in text or 'destroyed but it is pending' in text)
    path = tmp_path / 'server.log'; path.write_text(prefix + text, encoding='utf-8')
    with pytest.raises(AssertionError, match='backend session cleanup'):
        FIXTURES['_assert_clean_lifecycle_log'](path)


@pytest.mark.parametrize('message', ['ERROR:transport:write failed', 'CRITICAL:server:resource failure'])
def test_backend_log_guard_rejects_error_records_without_tracebacks(tmp_path, message):
    """R80: structured error severity does not depend on traceback text."""
    path = tmp_path / 'server.log'; path.write_text(message, encoding='utf-8')
    with pytest.raises(AssertionError, match='backend session cleanup'):
        FIXTURES['_assert_clean_lifecycle_log'](path)


@pytest.mark.parametrize('level', ['WARNING', 'ERROR', 'CRITICAL'])
def test_owned_launcher_records_error_severity_independently_of_text(level):
    """R80: error records fail the owned process while ordinary warnings remain warnings."""
    import logging
    handler_type = runpy.run_path(str(Path(__file__).parent / 'browser/server.py'))['_BackendErrors']
    errors = []; handler = handler_type(errors)
    logger = logging.getLogger('alg_graphs_test_backend_records')
    previous = logger.handlers, logger.propagate, logger.level
    logger.handlers = [handler]; logger.propagate = False; logger.setLevel(logging.DEBUG)
    try: logger.log(getattr(logging, level), 'controlled %s record', level)
    finally: logger.handlers, logger.propagate, logger.level = previous; handler.close()
    assert len(errors) == (0 if level == 'WARNING' else 1)
    if errors: assert 'controlled '+level+' record' in str(errors[0])


def test_owned_launcher_preserves_original_async_exception_without_stack():
    """R80: structured exception records retain the underlying failure object."""
    import logging
    handler_type = runpy.run_path(str(Path(__file__).parent / 'browser/server.py'))['_BackendErrors']
    original = RuntimeError('future failed without stack')
    errors = []; handler = handler_type(errors)
    record = logging.LogRecord('asyncio', logging.ERROR, __file__, 0, 'Future exception was never retrieved', (),
                               (type(original), original, None))
    handler.handle(record)
    assert errors == [original]
    handler.close()

@pytest.mark.parametrize('failed_frame', range(5), ids=['header','metadata','content','buffer-header','buffer-payload'])
async def test_panel_partial_message_disconnect_retains_earlier_futures(monkeypatch, failed_frame):
    """R81: the installed Panel dispatcher must return every started frame write on disconnect."""
    import asyncio
    from types import SimpleNamespace
    from panel.io.document import dispatch_tornado
    from tornado.websocket import WebSocketClosedError, WebSocketHandler

    socket = object.__new__(WebSocketHandler)
    socket.ws_connection = SimpleNamespace(is_closing=lambda: False)
    connection = SimpleNamespace(_socket=socket)
    message = SimpleNamespace(header_json='header',metadata_json='metadata',content_json='content',
                              _buffers=[SimpleNamespace(ref={'id':'payload'},to_bytes=lambda:b'data')])
    started = []
    writes = []
    def write_message(self, frame, binary=False):
        assert self is socket
        writes.append((frame,binary))
        if len(started) == failed_frame:
            raise WebSocketClosedError()
        future = asyncio.get_running_loop().create_future()
        future.set_exception(WebSocketClosedError())
        started.append(future)
        return future
    monkeypatch.setattr(WebSocketHandler, 'write_message', write_message)
    try:
        returned = dispatch_tornado(connection, msg=message)
        assert list(returned) == started
        assert len(writes) == failed_frame + 1
        results = await asyncio.gather(*returned, return_exceptions=True)
        assert all(isinstance(error, WebSocketClosedError) for error in results)
        if failed_frame == 4:
            assert writes[-1] == (b'data', True)
    finally:
        # A failing old dispatcher must not leak the test's intentionally failed futures.
        await asyncio.gather(*started, return_exceptions=True)


class _BrowserEmitter:
    def __init__(self): self.listeners = {}
    def on(self, name, callback): self.listeners.setdefault(name, []).append(callback)
    def remove_listener(self, name, callback): self.listeners[name].remove(callback)
    def emit(self, name, value):
        for callback in list(self.listeners.get(name, [])): callback(value)

class _BrowserPage(_BrowserEmitter):
    def __init__(self, url='about:blank'):
        super().__init__();self.url=url

class _BrowserContext(_BrowserEmitter):
    def __init__(self):
        super().__init__();self.pages=[_BrowserPage()];self.closes=0;self.close_error=None
    def close(self):
        self.closes+=1
        self.pages[0].emit('pageerror',RuntimeError('frontend failed during close'))
        self.emit('close',self)
        if self.close_error:raise self.close_error


def test_frontend_errors_cover_existing_new_and_closing_pages(tmp_path):
    """R84: all context pages remain observed through closure; caller listeners survive."""
    import json
    context=_BrowserContext();caller=lambda error:None
    context.pages[0].on('pageerror',caller)
    recorder=FIXTURES['_FrontendErrors'](context,'multipage')
    context.pages[0].emit('pageerror',ValueError('existing page failed'))
    new=_BrowserPage('http://local/probe');context.pages.append(new);context.emit('page',new)
    new.emit('pageerror',ValueError('new page failed'));context.close()
    path=tmp_path/'frontend.json'
    with pytest.raises(AssertionError,match='frontend'):
        recorder.finish(path)
    data=json.loads(path.read_text(encoding='utf-8'))
    assert len(data['errors'])==3 and data['test']=='multipage'
    assert data['errors'][1]['url']=='http://local/probe'
    assert context.pages[0].listeners['pageerror']==[caller]
    assert not new.listeners['pageerror'] and not context.listeners['page'] and not context.listeners['close']


def test_frontend_context_fixture_closes_every_context_before_reporting(tmp_path,monkeypatch):
    """R84: teardown observes close errors, drains all contexts and retains each failure."""
    contexts=[];options=[]
    def factory(**kwargs):
        context=_BrowserContext();contexts.append(context);options.append(kwargs);return context
    monkeypatch.chdir(tmp_path)
    generator=FIXTURES['new_context'].__wrapped__(factory,SimpleNamespace(node=SimpleNamespace(nodeid='multipage-test')))
    create=next(generator);first=create(locale='en-US');second=create()
    original=OSError('context close failed');first.close_error=original
    with pytest.raises(BaseExceptionGroup) as result:next(generator)
    assert original in result.value.exceptions
    assert first.closes==second.closes==1
    assert options==[{'locale':'en-US'},{}]
    assert len(list((tmp_path/'build/browser-proof').glob('frontend-*.json')))==2
    assert all(not context.listeners['page'] for context in contexts)


def test_frontend_context_fixture_does_not_close_an_already_closed_context(tmp_path,monkeypatch):
    """R84: manually closed owned contexts are reported without double-closing plugin wrappers."""
    context=_BrowserContext();monkeypatch.chdir(tmp_path)
    generator=FIXTURES['new_context'].__wrapped__(lambda **kwargs:context,SimpleNamespace(node=SimpleNamespace(nodeid='closed-context')))
    create=next(generator);assert create() is context;context.close()
    with pytest.raises(AssertionError,match='frontend'):next(generator)
    assert context.closes==1


def test_frontend_context_fixture_accepts_clean_contexts_and_detaches(tmp_path,monkeypatch):
    """R84: ordinary clean closure remains successful and releases only owned listeners."""
    context=_BrowserContext();context.close=lambda:context.emit('close',context)
    monkeypatch.chdir(tmp_path)
    generator=FIXTURES['new_context'].__wrapped__(lambda **kwargs:context,SimpleNamespace(node=SimpleNamespace(nodeid='clean-context')))
    create=next(generator);create()
    with pytest.raises(StopIteration):next(generator)
    assert not context.listeners['page'] and not context.listeners['close']


@pytest.mark.parametrize('dimension',[2,3])
def test_disconnect_probe_publishes_actual_viewer_trace(dimension):
    """R84: the served disconnect probe must edit a real control and publish its node trace."""
    import ast
    import numpy as np
    import networkx as nx
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    owner=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},force_3d=dimension==3)
    owner.view().get_root(Document());pane=owner._pane;published=[]
    watcher=pane.param.watch(lambda event:published.append(event.new),'object',onlychanged=False)
    tree=ast.parse((Path(__file__).parent/'browser/app.py').read_text(encoding='utf-8'))
    function=next(node for node in ast.walk(tree) if isinstance(node,ast.FunctionDef) and node.name=='publish' and any(arg.arg=='owner' for arg in node.args.args))
    namespace={'owner':owner,'dimension':dimension,'np':np}
    exec(compile(ast.Module(body=[function],type_ignores=[]),'app.py','exec'),namespace)
    try:
        packet=namespace['publish']()
        assert owner.vis.node_size==26 and len(published)==1
        assert packet==dict(kind='viewer',dimension=dimension,node_size=26.0,trace_size=26)
    finally:pane.param.unwatch(watcher);owner.close()


@pytest.mark.parametrize('existing',[False,True])
@pytest.mark.parametrize('during_close',[False,True])
def test_frontend_crash_is_reported_without_a_page_error(tmp_path,existing,during_close):
    """R88: existing/new renderer crashes fail even when no JavaScript error fires."""
    import json
    context=_BrowserContext();page=context.pages[0]
    if not existing:context.pages.clear()
    caller=lambda event:None
    page.on('crash',caller);page.on('pageerror',caller)
    recorder=FIXTURES['_FrontendErrors'](context,'renderer-crash')
    if not existing:context.pages.append(page);context.emit('page',page)
    context.emit('page',page)  # A repeated notification must not duplicate listeners.
    def close():
        context.closes+=1
        if during_close:page.emit('crash',page)
        context.emit('close',context)
    context.close=close
    if not during_close:page.emit('crash',page)
    context.close();path=tmp_path/'frontend.json'
    with pytest.raises(AssertionError,match='frontend'):recorder.finish(path)
    report=json.loads(path.read_text(encoding='utf-8'))
    assert report['closed'] and report['test']=='renderer-crash' and context.closes==1
    assert report['errors']==[dict(event='crash',page=0,url='about:blank',message='Renderer crashed')]
    assert page.listeners['crash']==[caller] and page.listeners['pageerror']==[caller]
    assert not recorder.pages and recorder.context is None
    assert not context.listeners['page'] and not context.listeners['close']


def test_frontend_page_error_retains_typed_stack_diagnostics(tmp_path):
    """R88: JavaScript errors remain distinct from renderer crashes."""
    import json
    context=_BrowserContext();recorder=FIXTURES['_FrontendErrors'](context,'script-error')
    error=RuntimeError('script failed');error.stack='script failed\n    at owned-control.js:9'
    context.pages[0].emit('pageerror',error);context.emit('close',context)
    path=tmp_path/'frontend.json'
    with pytest.raises(AssertionError,match='script failed'):recorder.finish(path)
    report=json.loads(path.read_text(encoding='utf-8'))
    assert report['errors']==[dict(event='pageerror',page=0,url='about:blank',message='script failed',stack=error.stack)]
    assert not context.pages[0].listeners['pageerror'] and not context.pages[0].listeners['crash']



@pytest.mark.parametrize('drift',[None,'eye','center-x','center-z','up','projection','revision'])
def test_r139_camera_stability_assertion_rejects_non_eye_drift(drift, camera_snapshot_assertion):
    """A center, up, projection or revision reset must fail even when the eye survives the independent caller event."""
    from copy import deepcopy
    check=camera_snapshot_assertion
    expected=dict(native=dict(eye=dict(x=11.,y=1.,z=1.),center=dict(x=.5,y=0.,z=1.3),
                              up=dict(x=0.,y=0.,z=1.),projection=dict(type='perspective')),revision='r4')
    actual=deepcopy(expected)
    if drift is None:
        check(actual,expected)
        return
    if drift=='revision':actual['revision']='old'
    elif drift=='projection':actual['native']['projection']['type']='orthographic'
    else:
        component,axis=({'center-x':('center','x'),'center-z':('center','z')}.get(drift,(drift,'x')))
        actual['native'][component][axis]+=1
    with pytest.raises(AssertionError):check(actual,expected)



def test_r141_camera_sensitivity_runs_without_optional_browser_imports():
    """Core camera assertions must work even when browser packages are installed locally but explicitly unavailable to the test process."""
    import os
    import subprocess
    import sys
    script = r"""
import importlib.abc
import sys
class BrowserImportGuard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'axe_playwright_python', 'playwright', 'pytest_playwright'}:
            raise ModuleNotFoundError(f'Optional browser dependency imported: {fullname}')
sys.meta_path.insert(0, BrowserImportGuard())
import pytest
raise SystemExit(pytest.main(['tests/test_browser_configuration.py', '-k', 'r139_camera', '-q', '-p', 'pytest_asyncio.plugin']))
"""
    environment={**os.environ,'PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1'}
    result=subprocess.run([sys.executable,'-c',script],cwd=Path(__file__).resolve().parents[1],
                          env=environment,text=True,capture_output=True,timeout=60)
    assert result.returncode==0,result.stdout+result.stderr
    assert '7 passed' in result.stdout



@pytest.mark.parametrize('nested',[False,True])
def test_tab_input_waits_for_styles_before_one_native_click(nested):
    """The tab helper must wait for initial styles before physical input, including a nested Locator, without importing optional browser modules."""
    import ast
    source=(Path(__file__).parent/'browser'/'test_controls.py').read_text(encoding='utf-8')
    tree=ast.parse(source)
    selected=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='tab'
              or isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='_PAGE_STYLES_READY' for target in node.targets)]
    calls=[]
    class Page:
        ready=False
        def wait_for_function(self,predicate,timeout):
            assert predicate==namespace['_PAGE_STYLES_READY'] and timeout==5000
            calls.append('styles');self.ready=True
        def get_by_role(self,role,**kwargs):
            assert role=='tab' and kwargs==dict(name='Nodes',exact=True)
            return Element()
    page=Page()
    class Element:
        def click(self):
            assert page.ready,'Native input was sent before stylesheet readiness'
            calls.append('click')
        def to_have_attribute(self,key,value):
            assert key=='aria-selected' and value=='true'
            calls.append('selected')
    class Locator:
        def __init__(self):self.page=page
        def get_by_role(self,*args,**kwargs):return page.get_by_role(*args,**kwargs)
    namespace={'expect':lambda locator:locator}
    exec(compile(ast.Module(body=selected,type_ignores=[]),'tab_helper.py','exec'),namespace)
    namespace['tab'](Locator() if nested else page,'Nodes')
    assert calls==['styles','click','selected']


@pytest.mark.parametrize('value,expected',[('0/2',(0,2)),('1/2',(1,2)),('0/1',(0,1))])
def test_browser_shard_argument_accepts_explicit_zero_based_partition(value,expected):
    """R151: shard identity is explicit and stable across canonical and mirrored jobs."""
    assert FIXTURES['_parse_browser_shard'](value)==expected


@pytest.mark.parametrize('value',['','1','0/0','-1/2','2/2','1/1','0/02','0/2/3',None,3])
def test_browser_shard_argument_rejects_ambiguous_or_empty_partitions(value):
    """Invalid shard identities must fail rather than silently omit browser coverage."""
    with pytest.raises(pytest.UsageError):FIXTURES['_parse_browser_shard'](value)


@pytest.mark.parametrize('count',[2,7,17,100])
def test_browser_shards_are_balanced_disjoint_complete_and_order_independent(count):
    """R151: every collected case belongs to exactly one deterministic balanced shard."""
    ids=[f'tests/browser/test_controls.py::case_{i:03d}[webkit]' for i in range(count)]
    choose=FIXTURES['_partition_browser_ids']
    a,b=choose(ids,0,2),choose(ids,1,2)
    assert not set(a)&set(b) and set(a)|set(b)==set(ids)
    assert abs(len(a)-len(b))<=1
    assert choose(list(reversed(ids)),0,2)==a and choose(ids[1:]+ids[:1],1,2)==b


@pytest.mark.parametrize('ids,total',[([],2),(['same','same'],2),(['only'],2)])
def test_browser_shards_reject_duplicate_or_empty_work(ids,total):
    """No job may pass with duplicate identities or an empty assigned partition."""
    with pytest.raises(pytest.UsageError):FIXTURES['_partition_browser_ids'](ids,0,total)


def test_browser_shard_collection_invalidates_prior_completion(tmp_path,monkeypatch):
    """A new/collection-only invocation cannot reuse an old successful receipt or claim unexecuted cases."""
    import json
    monkeypatch.chdir(tmp_path);monkeypatch.setenv('COMPATIBILITY','local');monkeypatch.setenv('GITHUB_SHA','unit-source')
    path=Path('build/browser-coverage/local/webkit/shard-0.json');path.parent.mkdir(parents=True)
    path.write_text(json.dumps(dict(complete=True)),encoding='utf-8')
    excluded=[];options={'--browser-shard':'0/2','--browser':['webkit']}
    config=SimpleNamespace(getoption=lambda name:options[name],stash=pytest.Stash(),
                           hook=SimpleNamespace(pytest_deselected=lambda items:excluded.extend(items)))
    items=[SimpleNamespace(nodeid=f'case-{i}') for i in range(6)]
    FIXTURES['pytest_collection_modifyitems'](config,items)
    assert len(items)==len(excluded)==3
    packet=json.loads(path.read_text());assert packet['complete'] is False and packet['passed_ids']==[]
    FIXTURES['pytest_sessionfinish'](SimpleNamespace(config=config),0)
    packet=json.loads(path.read_text());assert packet['complete'] is False and packet['passed_ids']==[]


@pytest.fixture
def browser_coverage_receipts(tmp_path):
    import json
    root=tmp_path/'coverage'
    for endpoint in ('minimum','current'):
        for browser in ('chromium','webkit'):
            ids=[f'test_{i}[{browser}]' for i in range(6)]
            for index in range(2):
                path=root/endpoint/browser/f'shard-{index}.json';path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(json.dumps(dict(source='unit-source',endpoint=endpoint,browser=browser,shard_index=index,
                    shard_total=2,all_ids=ids,selected_ids=ids[index::2],passed_ids=ids[index::2],exitstatus=0,complete=True)),encoding='utf-8')
    return root


def test_complete_browser_receipts_qualify_all_four_lanes(browser_coverage_receipts):
    """The independent gate accepts complete exact-source execution across all eight shard receipts."""
    validator=runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/check_browser_shards.py'))['validate_coverage']
    summary=validator(browser_coverage_receipts,'unit-source')
    assert len(summary['lanes'])==4 and all(lane['cases']==6 for lane in summary['lanes'].values())


@pytest.mark.parametrize('mutation',['missing-receipt','missing-case','duplicate','wrong-source','skipped','failed','partial',
                                    'different-inventory','wrong-lane','wrong-index','extra-shard','unbalanced','duplicate-pass','null-receipt'])
def test_browser_coverage_gate_rejects_incomplete_or_inconsistent_evidence(browser_coverage_receipts,mutation):
    """R151: CI must fail on missing, duplicated, skipped, wrong-source or failed execution instead of treating shards as full coverage."""
    import json
    root=browser_coverage_receipts;path=root/'current/webkit/shard-1.json';packet=json.loads(path.read_text())
    if mutation=='missing-receipt':path.unlink()
    elif mutation=='null-receipt':path.write_text('null')
    else:
        if mutation=='missing-case':packet['selected_ids']=packet['selected_ids'][1:];packet['passed_ids']=packet['selected_ids']
        elif mutation=='duplicate':packet['selected_ids']=['test_0[webkit]',*packet['selected_ids'][1:]];packet['passed_ids']=packet['selected_ids']
        elif mutation=='wrong-source':packet['source']='other'
        elif mutation=='skipped':packet['passed_ids']=packet['passed_ids'][1:]
        elif mutation=='failed':packet['exitstatus']=1
        elif mutation=='partial':packet['complete']=False
        elif mutation=='different-inventory':packet['all_ids']=sorted([*packet['all_ids'],'test_extra[webkit]'])
        elif mutation=='wrong-lane':packet['endpoint']='minimum'
        elif mutation=='wrong-index':packet['shard_index']=0
        elif mutation=='extra-shard':path=path.with_name('shard-2.json')
        elif mutation=='duplicate-pass':packet['passed_ids']=sorted([*packet['passed_ids'],packet['passed_ids'][0]])
        elif mutation=='unbalanced':
            peer=path.with_name('shard-0.json');first=json.loads(peer.read_text());first['selected_ids']=first['passed_ids']=first['all_ids'][:1];peer.write_text(json.dumps(first))
            packet['selected_ids']=packet['passed_ids']=packet['all_ids'][1:]
        path.write_text(json.dumps(packet),encoding='utf-8')
    validator=runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/check_browser_shards.py'))['validate_coverage']
    with pytest.raises(ValueError):validator(root,'unit-source')


@pytest.mark.parametrize('error_type', [RuntimeError, KeyboardInterrupt])
@pytest.mark.parametrize('diagnostic_failure', ['backend', 'frontend', 'cleanup'])
def test_camera_evidence_preserves_primary_failure_and_releases_observers(tmp_path, monkeypatch, error_type, diagnostic_failure):
    """R154: diagnostic provider/cleanup failures cannot replace the original camera failure or strand its handle."""
    import ast, json
    from contextlib import contextmanager
    source = Path(__file__).parent / 'browser/test_controls.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ('_diagnostic_error_text','_camera_snapshot','_camera_failure_evidence')]
    assert len(selected) == 3
    class Witness:
        disposed = False
        def evaluate(self, expression):
            if 'snapshot' in expression:
                if diagnostic_failure == 'frontend': raise ValueError('snapshot unavailable')
                return dict(events=[],errors=[],dropped=0,native_camera=None,providers=[])
            if diagnostic_failure == 'cleanup' and not repaired[0] and 'dispose' in expression: raise ValueError('observer release failed')
        def dispose(self): self.disposed = True
    witness = Witness()
    repaired = [False]
    deferred = []
    def reject(**kwargs): raise ValueError('backend unavailable')
    viewer = SimpleNamespace(is_closed=lambda:False,evaluate_handle=lambda script:witness,
                             get_by_role=lambda *args,**kwargs:SimpleNamespace(click=reject))
    namespace = dict(Path=Path,json=json,contextmanager=contextmanager,_CAMERA_DIAGNOSTICS='observer',diagnostics=lambda page:{})
    exec(compile(ast.Module(body=selected,type_ignores=[]),'camera_evidence.py','exec'),namespace)
    monkeypatch.chdir(tmp_path)
    primary = error_type('original camera failure')
    with pytest.raises(error_type) as caught:
        with namespace['_camera_failure_evidence'](viewer,'camera-case',defer_release=deferred.append): raise primary
    assert caught.value is primary
    assert witness.disposed is (diagnostic_failure != "cleanup")
    repaired[0]=True
    assert len(deferred)==1
    deferred[0]();deferred[0]()
    assert witness.disposed
    packet = json.loads(next(Path('build/browser-proof').glob('camera-failure-*.json')).read_text())
    assert packet['test'] == 'camera-case' and packet['failure']['message'] == str(primary)
    assert any('backend' in error for error in packet['capture_errors'])
    if diagnostic_failure != 'backend': assert any(diagnostic_failure in error for error in packet['capture_errors'])


def test_camera_evidence_success_does_not_publish_a_failure(tmp_path, monkeypatch):
    """R154: normal checks release the observer without manufacturing failure evidence."""
    import ast, json
    from contextlib import contextmanager
    tree = ast.parse((Path(__file__).parent/'browser/test_controls.py').read_text(encoding='utf-8'))
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ('_diagnostic_error_text','_camera_snapshot','_camera_failure_evidence')]
    released = []
    deferred = []
    witness = SimpleNamespace(evaluate=lambda expression:released.append('attach' if 'attach' in expression else 'observer'),dispose=lambda:released.append('handle'))
    namespace = dict(Path=Path,json=json,contextmanager=contextmanager,_CAMERA_DIAGNOSTICS='observer')
    exec(compile(ast.Module(body=selected,type_ignores=[]),'camera_evidence.py','exec'),namespace)
    monkeypatch.chdir(tmp_path)
    with namespace['_camera_failure_evidence'](SimpleNamespace(is_closed=lambda:False,evaluate_handle=lambda script:witness),'healthy',defer_release=deferred.append): pass
    assert len(deferred)==1
    deferred[0]()
    assert released == ['attach','observer','handle'] and not Path('build/browser-proof').exists()


@pytest.mark.parametrize('error_type', [RuntimeError,KeyboardInterrupt])
def test_r157_camera_attachment_failure_retains_handle_for_release(tmp_path,monkeypatch,error_type):
    """The witness handle exists before attachment can fail, so even cancellation owns cleanup."""
    import ast,json
    from contextlib import contextmanager
    tree=ast.parse((Path(__file__).parent/'browser/test_controls.py').read_text(encoding='utf-8'))
    selected=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in ('_diagnostic_error_text','_camera_snapshot','_camera_failure_evidence')]
    primary=error_type('attach failed after effect')
    released=[];deferred=[]
    def evaluate(expression):
        if 'attach' in expression: raise primary
        if 'dispose' in expression: released.append('observer')
        return dict(events=[],errors=[],dropped=0)
    witness=SimpleNamespace(evaluate=evaluate,dispose=lambda:released.append('handle'))
    viewer=SimpleNamespace(is_closed=lambda:False,evaluate_handle=lambda source:witness,get_by_role=lambda *args,**kwargs:SimpleNamespace(click=lambda **kwargs:None))
    namespace=dict(Path=Path,json=json,contextmanager=contextmanager,_CAMERA_DIAGNOSTICS='observer',diagnostics=lambda page:{})
    exec(compile(ast.Module(body=selected,type_ignores=[]),'camera_evidence.py','exec'),namespace)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(error_type) as caught:
        with namespace['_camera_failure_evidence'](viewer,'attach-case',defer_release=deferred.append):
            pytest.fail('A failed attachment cannot execute the camera interaction')
    assert caught.value is primary and released==['observer','handle']
    assert len(deferred)==1
    deferred[0]();assert released==['observer','handle']


@pytest.mark.parametrize('stage',['listeners','handle'])
@pytest.mark.parametrize('after',[False,True])
def test_r161_diagnostic_finalizer_owns_failed_release_stages(tmp_path,monkeypatch,stage,after):
    """Repair retries the retained exact stage and never queries a handle already disposed after effect."""
    import ast,json
    from contextlib import contextmanager
    tree=ast.parse((Path(__file__).parent/'browser/test_controls.py').read_text(encoding='utf-8'))
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('_diagnostic_error_text','_camera_snapshot','_camera_failure_evidence')]
    namespace=dict(Path=Path,json=json,contextmanager=contextmanager,_CAMERA_DIAGNOSTICS='observer')
    exec(compile(ast.Module(body=selected,type_ignores=[]),'evidence.py','exec'),namespace)
    counts={'listeners':0,'handle':0};pending=[1];disposed=[False];broken=[True];deferred=[]
    error=RuntimeError('release stage')
    def evaluate(expression):
        assert not disposed[0], 'A disposed handle cannot repair listener cleanup'
        if 'dispose' not in expression:return
        counts['listeners']+=1
        if stage=='listeners' and broken[0] and not after:raise error
        pending[0]=0
        if stage=='listeners' and broken[0]:raise error
    def dispose():
        assert pending[0]==0
        counts['handle']+=1
        if stage=='handle' and broken[0] and not after:raise error
        disposed[0]=True
        if stage=='handle' and broken[0]:raise error
    witness=SimpleNamespace(evaluate=evaluate,dispose=dispose)
    viewer=SimpleNamespace(evaluate_handle=lambda source:witness,is_closed=lambda:False)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(BaseExceptionGroup) as caught:
        with namespace['_camera_failure_evidence'](viewer,'release-case',defer_release=deferred.append):pass
    assert caught.value.exceptions==(error,)
    assert len(deferred)==1
    if stage=='listeners':assert not disposed[0] and counts['handle']==0
    broken[0]=False;deferred[0]();deferred[0]()
    assert pending[0]==0 and disposed[0]
    assert counts==({'listeners':2,'handle':1} if stage=='listeners' else {'listeners':1,'handle':2})


def test_r161_closed_page_reclaims_listeners_without_querying_dead_context(tmp_path,monkeypatch):
    """Page destruction proves native retirement; the finalizer need not evaluate a destroyed context."""
    import ast,json
    from contextlib import contextmanager
    tree=ast.parse((Path(__file__).parent/'browser/test_controls.py').read_text(encoding='utf-8'))
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('_diagnostic_error_text','_camera_snapshot','_camera_failure_evidence')]
    namespace=dict(Path=Path,json=json,contextmanager=contextmanager,_CAMERA_DIAGNOSTICS='observer')
    exec(compile(ast.Module(body=selected,type_ignores=[]),'evidence.py','exec'),namespace)
    closed=[False];released=[];deferred=[]
    def evaluate(expression):
        assert not closed[0]
    viewer=SimpleNamespace(evaluate_handle=lambda source:SimpleNamespace(evaluate=evaluate,dispose=lambda:released.append('handle')),is_closed=lambda:closed[0])
    monkeypatch.chdir(tmp_path)
    with namespace['_camera_failure_evidence'](viewer,'closed-context',defer_release=deferred.append):closed[0]=True
    deferred[0]();assert released==['handle']


@pytest.fixture
def r165_evidence_namespace(tmp_path,monkeypatch):
    """Compile the actual optional-browser helper for core-only fault checks."""
    import ast,json
    from contextlib import contextmanager
    source=Path(__file__).parent/'browser/test_controls.py'
    tree=ast.parse(source.read_text(encoding='utf-8'))
    selected=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('_diagnostic_error_text','_camera_snapshot','_camera_failure_evidence')]
    namespace=dict(Path=Path,json=json,contextmanager=contextmanager,_CAMERA_DIAGNOSTICS='observer',diagnostics=lambda page:{})
    exec(compile(ast.Module(body=selected,type_ignores=[]),'r165_evidence.py','exec'),namespace)
    monkeypatch.chdir(tmp_path)
    return namespace


@pytest.mark.parametrize('kind',['ordinary','long','exception','cancellation'])
def test_r165_error_formatting_is_nonthrowing_and_bounded(r165_evidence_namespace,kind):
    """R165: evidence retains bounded text or an explicit fallback even when formatting raises cancellation."""
    class Foreign(RuntimeError):
        def __str__(self):raise (KeyboardInterrupt('format') if kind=='cancellation' else ValueError('format'))
    error=RuntimeError('normal' if kind=='ordinary' else 'x'*4096) if kind in ('ordinary','long') else Foreign('primary')
    message=r165_evidence_namespace['_diagnostic_error_text'](error)
    assert type(message) is str and len(message)<=1024
    assert message=={'ordinary':'normal','exception':'Unprintable Foreign','cancellation':'Unprintable Foreign'}.get(kind,message)
    if kind=='long':assert len(message)==1024 and message.endswith('...[truncated]')


@pytest.mark.parametrize('kind',['exception','cancellation'])
@pytest.mark.parametrize('stage',['primary','frontend','backend','cleanup','write','logging'])
def test_r165_formatting_failure_never_replaces_primary(r165_evidence_namespace,monkeypatch,kind,stage):
    """R165: independent evidence and fallback failures preserve original identity plus unfinished release ownership."""
    import json
    class Foreign(RuntimeError):
        def __str__(self):raise (KeyboardInterrupt('format') if kind=='cancellation' else ValueError('format'))
    secondary=Foreign('secondary');primary=Foreign('primary') if stage=='primary' else AssertionError('original failure')
    broken=[True];disposed=[];deferred=[];logs=[]
    def evaluate(expression):
        if ('snapshot' in expression and stage=='frontend') or ('dispose' in expression and stage=='cleanup' and broken[0]):raise secondary
        if 'snapshot' in expression:return dict(events=[],errors=[],dropped=0)
    def click(**kwargs):raise secondary if stage=='backend' else ValueError('backend unavailable')
    witness=SimpleNamespace(evaluate=evaluate,dispose=lambda:disposed.append(True))
    viewer=SimpleNamespace(evaluate_handle=lambda source:witness,is_closed=lambda:False,get_by_role=lambda *a,**k:SimpleNamespace(click=click))
    if stage in ('write','logging'):
        write=Path.write_text
        def fail_write(path,*args,**kwargs):
            if path.name.startswith('camera-failure-'):raise secondary
            return write(path,*args,**kwargs)
        monkeypatch.setattr(Path,'write_text',fail_write)
        def log(*args):
            logs.append(args)
            if stage=='logging':raise secondary
        r165_evidence_namespace['print']=log
    with pytest.raises(type(primary)) as caught:
        with r165_evidence_namespace['_camera_failure_evidence'](viewer,'r165-case',defer_release=deferred.append):raise primary
    assert caught.value is primary and len(deferred)==1
    assert bool(disposed) is (stage!='cleanup')
    broken[0]=False;deferred[0]();deferred[0]();assert disposed==[True]
    paths=list(Path('build/browser-proof').glob('camera-failure-*.json'))
    if stage in ('write','logging'):
        assert not paths and len(logs)==1 and logs[0][1]=='Unprintable Foreign'
    else:
        packet=json.loads(paths[0].read_text())
        assert packet['failure']['message']==('Unprintable Foreign' if stage=='primary' else 'original failure')
        if stage in ('frontend','backend','cleanup'):assert stage+': Unprintable Foreign' in packet['capture_errors']



def test_linked_projection_input_waits_for_styles_before_baseline_and_click():
    """A visible projection action needs imported CSS before sampling its baseline and sending one trusted input."""
    import ast
    tree=ast.parse((Path(__file__).parent/'browser'/'test_controls.py').read_text(encoding='utf-8'))
    selected=[]
    for node in tree.body:
        if isinstance(node,ast.FunctionDef) and node.name in ('test_linked_projection_observers_update_actual_controls_and_layers','_assert_linked_projection'):
            node.decorator_list=[];selected.append(node)
        elif isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_PAGE_STYLES_READY' for t in node.targets):selected.append(node)
    calls=[]
    class Element:
        def click(self):
            assert page.ready and calls[-1]=='baseline','Projection input preceded readiness/baseline'
            calls.append('click')
        def to_have_count(self,value):
            assert value==0;calls.append('no errors')
    class Page:
        ready=False
        def wait_for_function(self,predicate,timeout):
            assert predicate==namespace['_PAGE_STYLES_READY'] and timeout==5000
            self.ready=True;calls.append('styles')
        def get_by_role(self,role,**kwargs):
            assert role=='button' and kwargs==dict(name='Project linked gui',exact=True)
            return Element()
        def locator(self,selector):
            assert selector=='[data-gv-error]';return Element()
    page=Page()
    def baseline(viewer):
        assert viewer is page and page.ready,'Baseline sampled before stylesheet readiness'
        calls.append('baseline');return dict(dimension=2,publications=0)
    def state(viewer,key,value):
        assert viewer is page;calls.append((key,value))
    def rendered(viewer,predicate,expected):
        assert viewer is page and expected=='scatter3d';calls.append('plot')
    namespace=dict(diagnostics=baseline,wait_state=state,wait_plot=rendered,expect=lambda element:element)
    exec(compile(ast.Module(body=selected,type_ignores=[]),'linked_input.py','exec'),namespace)
    namespace['test_linked_projection_observers_update_actual_controls_and_layers'](page,'gui')
    assert calls==['styles','baseline','click',('dimension',3),'plot',('publications',2),'no errors']


def test_css_probe_uses_shared_helper_and_page_scoped_interception():
    """The held-CSS probe shares assertions without invoking a test or patching the Page class."""
    import ast
    tree=ast.parse((Path(__file__).parent/'browser'/'test_controls.py').read_text(encoding='utf-8'))
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='test_linked_projection_input_waits_for_imported_css')
    calls=[n for n in ast.walk(fn) if isinstance(n,ast.Call)]
    assert any(isinstance(c.func,ast.Name) and c.func.id=='_assert_linked_projection' for c in calls)
    assert not any(isinstance(c.func,ast.Name) and c.func.id.startswith('test_') for c in calls)
    patch=next(c for c in calls if isinstance(c.func,ast.Attribute) and c.func.attr=='setattr')
    assert isinstance(patch.args[0],ast.Name) and patch.args[0].id=='viewer'
