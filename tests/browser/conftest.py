"""Launch or borrow a Panel server; drive public controls in installed browsers."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from uuid import uuid4
import pytest


class _FrontendErrors:
    """Observe every page until its owned context has completed closure."""

    def __init__(self, context, test):
        self.context, self.test = context, test
        self.pages, self.errors, self.closed = {}, [], False
        self._on_page = self._attach
        self._on_close = lambda context: setattr(self, 'closed', True)
        context.on('page', self._on_page)
        context.on('close', self._on_close)
        for page in context.pages:
            self._attach(page)

    def _attach(self, page):
        if page in self.pages:
            return
        identity = len(self.pages)
        def failed(error):
            detail = dict(event='pageerror', page=identity, url=page.url, message=str(error))
            if stack := getattr(error, 'stack', None):
                detail['stack'] = stack
            self.errors.append(detail)
        def crashed(*args):
            self.errors.append(dict(event='crash', page=identity, url=page.url, message='Renderer crashed'))
        callbacks = {'pageerror': failed, 'crash': crashed}
        self.pages[page] = callbacks
        for event, callback in callbacks.items():
            page.on(event, callback)

    def finish(self, path):
        import json
        errors = []
        def finish(function, *args, **kwargs):
            try: function(*args, **kwargs)
            except BaseException as error: errors.append(error)
        finish(path.parent.mkdir, parents=True, exist_ok=True)
        finish(path.write_text, json.dumps(dict(test=self.test, closed=self.closed, errors=self.errors), indent=2), encoding='utf-8')
        finish(self.context.remove_listener, 'page', self._on_page)
        finish(self.context.remove_listener, 'close', self._on_close)
        for page, callbacks in self.pages.items():
            for event, callback in callbacks.items():
                finish(page.remove_listener, event, callback)
        self.pages.clear()
        self.context = None
        if self.errors:
            errors.append(AssertionError('Unexpected frontend page errors in '+str(path)+'\n'+'\n'.join(item['message'] for item in self.errors)))
        if len(errors) == 1: raise errors[0]
        if errors: raise BaseExceptionGroup('Frontend reporting and cleanup failed', errors)


@pytest.fixture
def frontend_error_recorder():
    return _FrontendErrors


@pytest.fixture
def new_context(new_context, request):
    """Close all owned contexts through Playwright's artifact wrapper before asserting errors."""
    from hashlib import sha256
    contexts = []
    def create(**kwargs):
        context = new_context(**kwargs)
        recorder = _FrontendErrors(context, request.node.nodeid)
        contexts.append((context, recorder))
        return context
    try:
        yield create
    finally:
        errors = []
        for context, recorder in contexts:
            if not recorder.closed:
                try: context.close()
                except BaseException as error: errors.append(error)
            path = Path('build/browser-proof') / ('frontend-'+sha256(request.node.nodeid.encode()).hexdigest()[:16]+'-'+uuid4().hex+'.json')
            try: recorder.finish(path)
            except BaseException as error: errors.append(error)
        if len(errors) == 1: raise errors[0]
        if errors: raise BaseExceptionGroup('Owned browser context cleanup failed', errors)


@pytest.fixture(scope="session")
def browser(owned_server_stack, browser):
    """Keep the app server alive until Playwright finishes closing its browser."""
    return browser


@pytest.fixture(scope="session")
def owned_server_stack():
    """Own lazy server acquisitions until every dependent browser has closed."""
    with ExitStack() as stack:
        yield stack


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args, browser_name, request):
    if browser_name != "chromium":
        return browser_type_launch_args
    if request.config.getoption("--native-gpu"):
        return {**browser_type_launch_args, "args": [*browser_type_launch_args.get("args", []), "--enable-webgl"]}
    return {**browser_type_launch_args, "args": ["--enable-webgl", "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader", "--no-sandbox"]}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "viewport": {"width": 1440, "height": 1100}, "accept_downloads": True}


def _assert_clean_lifecycle_log(path):
    """A browser pass is not a pass when owned backend session cleanup failed."""
    lifecycle = re.compile(r'on_session_destroyed|DocumentLifecycleHandler|session[_ -]?(?:destroy|cleanup)', re.I)
    failure = re.compile(r'failed|error|exception|traceback', re.I)
    error_record = re.compile(r'^\s*(?:ERROR|CRITICAL)(?::|\s)')
    async_failure = re.compile(r'^\s*(?:Task|Future) (?:exception was never retrieved|was destroyed but it is pending)')
    lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
    errors = [f'{index}: {line}' for index, line in enumerate(lines, 1)
              if (lifecycle.search(line) and failure.search(line))
              or 'Error running application handler' in line
              or 'Uncaught exception' in line
              or 'Traceback (most recent call last):' in line
              or 'Exception in callback' in line
              or error_record.search(line) or async_failure.search(line)]
    assert not errors, 'Unexpected backend session cleanup failures in '+str(path)+'\n'+'\n'.join(errors)


@contextmanager
def _owned_viewer_server(directory, *, expiration_ms=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    path = directory / 'server.log'
    log = path.open('w', encoding='utf-8')
    launcher = Path(__file__).with_name('server.py')
    command = [sys.executable, str(launcher), '--port', str(port)]
    if expiration_ms is not None:
        command.extend(['--expiration-ms', str(expiration_ms)])
    process = None
    body_error = None
    try:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, text=True,
                                   stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(path.read_text(encoding='utf-8'))
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=.2):
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise TimeoutError('Panel integration server did not start')
        yield f'http://127.0.0.1:{port}/app'
    except BaseException as error:
        body_error = error
        raise
    finally:
        errors = []
        def finish(function, *args, **kwargs):
            try:
                return function(*args, **kwargs)
            except BaseException as error:
                errors.append(error)
        if process is not None:
            running = finish(process.poll) is None
            pipe = getattr(process, 'stdin', None)
            if running:
                if pipe is None:
                    errors.append(RuntimeError('Panel server has no shutdown pipe'))
                else:
                    finish(pipe.write, 'stop\n')
                    finish(pipe.flush)
            if pipe is not None:
                finish(pipe.close)
            try:
                status = process.wait(timeout=10)
            except subprocess.TimeoutExpired as error:
                failure = TimeoutError('Panel server shutdown timed out; forced kill required')
                failure.__cause__ = error
                errors.append(failure)
                finish(process.kill)
                finish(process.wait, timeout=10)
            except BaseException as error:
                errors.append(error)
                finish(process.kill)
                finish(process.wait, timeout=10)
            else:
                if not running or status != 0:
                    errors.append(RuntimeError(f'Panel server exited unexpectedly (status {status})'))
        finish(log.close)
        import shutil
        destination = Path('build/browser-server.log')
        finish(destination.parent.mkdir, parents=True, exist_ok=True)
        finish(shutil.copyfile, path, destination)
        archive = Path('build/browser-server-logs') / f'{directory.name}-{uuid4().hex}.log'
        finish(archive.parent.mkdir, parents=True, exist_ok=True)
        finish(shutil.copyfile, path, archive)
        finish(_assert_clean_lifecycle_log, path)
        if errors:
            if body_error is not None:
                errors.insert(0, body_error)
            if len(errors) == 1:
                raise errors[0]
            raise BaseExceptionGroup('Owned browser server cleanup failed', errors) from None


@pytest.fixture(scope='session')
def viewer_url(tmp_path_factory, request, owned_server_stack):
    supplied = request.config.getoption('--viewer-url')
    if supplied:
        from urllib.parse import urlsplit
        parsed = urlsplit(supplied)
        if parsed.scheme not in {'http', 'https'} or not parsed.netloc or parsed.query or parsed.fragment:
            raise ValueError('--viewer-url must be an HTTP(S) app URL without a query or fragment')
        yield supplied.rstrip('/')
        return
    yield owned_server_stack.enter_context(
        _owned_viewer_server(tmp_path_factory.mktemp('viewer-server')))


@pytest.fixture(scope='session')
def lifecycle_viewer_url(tmp_path_factory, owned_server_stack):
    # This harness check owns only its dedicated local server, even when the
    # other workflows borrow an external endpoint through --viewer-url.
    yield owned_server_stack.enter_context(
        _owned_viewer_server(tmp_path_factory.mktemp('lifecycle-server'), expiration_ms=2000))


@pytest.fixture(autouse=True)
def foreground_page(page):
    # Native :focus-visible and keyboard tests require the task tab in front.
    page.bring_to_front()


@pytest.fixture(params=[2, 3], ids=["2D", "3D"])
def viewer(page, viewer_url, request):
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda message: print("CONSOLE ERROR:", message.text) if message.type == "error" else None)
    page.goto(f"{viewer_url}?dimension={request.param}")
    plot = page.locator(".js-plotly-plot:visible")
    plot.wait_for()
    page.wait_for_function("plot => plot.data?.length > 0", arg=plot.element_handle())
    yield page
    assert errors == [], f'Unexpected browser script errors: {errors}'


# Opt-in CI partitioning; normal local --ui runs retain the complete suite.
_BROWSER_SHARD = pytest.StashKey[dict]()


def _parse_browser_shard(value):
    match=re.fullmatch(r'(0|[1-9][0-9]*)/([1-9][0-9]*)',value) if isinstance(value,str) else None
    if match is None or int(match[1])>=int(match[2]):
        raise pytest.UsageError('--browser-shard requires INDEX/TOTAL with 0 <= INDEX < TOTAL')
    return int(match[1]),int(match[2])


def _partition_browser_ids(nodeids,index,total):
    if not nodeids or len(nodeids)!=len(set(nodeids)):
        raise pytest.UsageError('Browser shards require nonempty unique test identities')
    if total>len(nodeids):
        raise pytest.UsageError('Browser shards must not be empty')
    return sorted(nodeids)[index::total]


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config,items):
    value=config.getoption('--browser-shard')
    if value is None:return
    import json,os
    index,total=_parse_browser_shard(value)
    browsers=config.getoption('--browser') or ['chromium']
    if len(browsers)!=1:raise pytest.UsageError('Use one --browser per sharded invocation')
    browser=browsers[0];endpoint=os.environ.get('COMPATIBILITY','local')
    if endpoint not in ('minimum','current','local'):raise pytest.UsageError('Unknown compatibility endpoint')
    all_ids=sorted(item.nodeid for item in items)
    selected=_partition_browser_ids(all_ids,index,total);chosen=set(selected)
    state=dict(source=os.environ.get('GITHUB_SHA') or os.environ.get('CI_COMMIT_SHA') or 'local-working-tree',
               endpoint=endpoint,browser=browser,shard_index=index,shard_total=total,
               all_ids=all_ids,selected_ids=selected,passed_ids=[],exitstatus=None,complete=False)
    path=Path('build/browser-coverage')/endpoint/browser/f'shard-{index}.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    # Replace any prior receipt with an explicitly incomplete invocation first.
    path.write_text(json.dumps(state,indent=2),encoding='utf-8')
    config.stash[_BROWSER_SHARD]=dict(path=path,state=state)
    excluded=[item for item in items if item.nodeid not in chosen]
    items[:]=[item for item in items if item.nodeid in chosen]
    config.hook.pytest_deselected(items=excluded)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item,call):
    outcome=yield
    owned=item.config.stash.get(_BROWSER_SHARD,None)
    if owned is None:return
    report=outcome.get_result()
    if report.when=='call' and report.passed and not hasattr(report,'wasxfail'):
        owned['state']['passed_ids'].append(report.nodeid)


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session,exitstatus):
    import json
    owned=session.config.stash.get(_BROWSER_SHARD,None)
    if owned is None:return
    state=owned['state'];state['passed_ids'].sort();state['exitstatus']=int(exitstatus)
    state['complete']=exitstatus==0 and state['passed_ids']==state['selected_ids']
    owned['path'].write_text(json.dumps(state,indent=2),encoding='utf-8')
