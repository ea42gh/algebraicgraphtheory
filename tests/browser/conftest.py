"""Launch or borrow a Panel server; drive public controls in installed browsers."""
from pathlib import Path
import socket
import subprocess
import sys
import time
import pytest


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


@pytest.fixture(scope="session")
def viewer_url(tmp_path_factory, request):
    supplied = request.config.getoption("--viewer-url")
    if supplied:
        from urllib.parse import urlsplit
        parsed = urlsplit(supplied)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.query or parsed.fragment:
            raise ValueError("--viewer-url must be an HTTP(S) app URL without a query or fragment")
        yield supplied.rstrip("/")
        return
    directory = tmp_path_factory.mktemp("viewer-server")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    log = (directory / "server.log").open("w", encoding="utf-8")
    app = Path(__file__).with_name("app.py")
    process = subprocess.Popen([sys.executable, "-m", "panel", "serve", str(app),
        "--address", "127.0.0.1", "--port", str(port), "--num-procs", "1"], stdout=log, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError((directory / "server.log").read_text(encoding="utf-8"))
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=.2):
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise TimeoutError("Panel integration server did not start")
        yield f"http://127.0.0.1:{port}/app"
    finally:
        process.terminate()
        try: process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill(); process.wait()
        log.close()
        import shutil
        destination = Path('build/browser-server.log'); destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(directory / 'server.log', destination)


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
