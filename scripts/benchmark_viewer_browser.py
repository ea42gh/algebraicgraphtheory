"""Opt-in Chromium timing and separate forced-GC memory observations; no time gates."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.parse import urlencode

from alg_graphs.benchmarks import Workload, environment, native_browser_memory


def wait_report(page, operation=None, closed=False):
    page.wait_for_function("""([operation, closed]) => {
      const find = root => {
        for (const pre of root.querySelectorAll('pre')) {
          try {const d=JSON.parse(pre.textContent);
            if (d.schema_version && (closed ? d.closed : d.operations?.[operation])) return true;
          } catch {}
        }
        return [...root.querySelectorAll('*')].some(n=>n.shadowRoot && find(n.shadowRoot));
      }; return find(document);
    }""", arg=[operation, closed], timeout=120000)
    return json.loads(page.locator('pre').inner_text())


def collect_memory(session, browser_session):
    # Intrusive collection is restricted to this separate pass, never timings.
    session.send('HeapProfiler.collectGarbage')
    heap = session.send('Runtime.getHeapUsage')
    dom = session.send('Memory.getDOMCounters')
    processes = browser_session.send('SystemInfo.getProcessInfo')['processInfo']
    return dict(heap=heap, dom=dom, **native_browser_memory(processes))


def server_rss(pid):
    if not sys.platform.startswith('linux'):
        return None
    import os
    return int(Path(f'/proc/{pid}/statm').read_text().split()[1]) * os.sysconf('SC_PAGE_SIZE')


def run(args):
    from playwright.sync_api import sync_playwright
    Workload(nodes=args.nodes, styles=args.styles)
    if args.samples < 1 or args.memory_cycles < 0:
        raise ValueError('Require positive samples and nonnegative memory cycles')
    output = args.output.resolve(); output.parent.mkdir(parents=True, exist_ok=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
    log = output.with_suffix('.server.log').open('w', encoding='utf-8')
    app = Path(__file__).with_name('viewer_benchmark_app.py')
    server = subprocess.Popen([sys.executable, '-m', 'panel', 'serve', str(app),
        '--address', '127.0.0.1', '--port', str(port),
        '--unused-session-lifetime', '100', '--check-unused-sessions', '100'], stdout=log, stderr=subprocess.STDOUT)
    result = dict(revision=args.revision, environment=environment(), timings=[], memory=[],
        memory_method='Separate pass, same Chromium page/context; two excluded warm cycles, forced renderer GC after close. Server RSS is uncollected process residency. CDP-scoped native renderer/GPU-process RSS is observed on Linux; GPU allocation bytes remain unavailable.')
    try:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if server.poll() is not None: raise RuntimeError('Panel benchmark server exited; inspect server log')
            try:
                with socket.create_connection(('127.0.0.1',port), timeout=.2): break
            except OSError: time.sleep(.1)
        else: raise TimeoutError('Panel benchmark server failed to start')
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=not args.visible, args=[
                '--enable-webgl', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'])
            try:
                page = browser.new_page(viewport=dict(width=1280,height=900))
                errors=[]; page.on('pageerror',lambda error: errors.append(str(error)))
                def load(dimension, samples):
                    query=urlencode(dict(nodes=args.nodes, styles=args.styles, dimension=dimension, samples=samples))
                    page.goto(f'http://127.0.0.1:{port}/viewer_benchmark_app?{query}')
                    page.locator('.js-plotly-plot:visible').wait_for()
                    page.get_by_role('button',name='Run measured edits',exact=True).wait_for()
                for dimension in (2,3):
                    load(dimension,args.samples)
                    page.get_by_role('button',name='Run measured edits',exact=True).click()
                    wait_report(page,'edit')
                    page.get_by_role('button',name='Measure transport echoes',exact=True).click()
                    report=wait_report(page,'echo')
                    result['timings'].append(dict(dimension=dimension,browser=report))
                    page.get_by_role('button',name='Close measured viewer',exact=True).click()
                    wait_report(page,closed=True)
                if args.memory_cycles:
                    session=page.context.new_cdp_session(page)
                    browser_session=browser.new_browser_cdp_session()
                    try:
                        for dimension in (2,3):
                            rows=[]
                            for cycle in range(args.memory_cycles+2):
                                load(dimension,2)
                                page.get_by_role('button',name='Run measured edits',exact=True).click()
                                wait_report(page,'edit')
                                before=collect_memory(session, browser_session)
                                page.get_by_role('button',name='Close measured viewer',exact=True).click()
                                closed=wait_report(page,closed=True)
                                page.locator('.js-plotly-plot:visible').wait_for(state='hidden')
                                after=collect_memory(session, browser_session)
                                if cycle>=2:
                                    rows.append(dict(cycle=cycle-1,before=before,after=after,
                                        closed=closed['closed'],instrumentation_attached=closed['instrumentation_attached'],
                                        visible_canvases=page.locator('canvas:visible').count(),server_rss_bytes=server_rss(server.pid)))
                            result['memory'].append(dict(dimension=dimension,cycles=rows))
                    finally:
                        session.detach()
                        browser_session.detach()
                assert not errors, errors
                result['browser_errors']=errors
            finally: browser.close()
    finally:
        server.terminate()
        try: server.wait(timeout=10)
        except subprocess.TimeoutExpired: server.kill(); server.wait()
        log.close()
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f'Saved {output}')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nodes',type=int,default=1000)
    parser.add_argument('--styles',type=int,default=8)
    parser.add_argument('--samples',type=int,default=30)
    parser.add_argument('--memory-cycles',type=int,default=10)
    parser.add_argument('--visible',action='store_true')
    parser.add_argument('--revision',default='unspecified')
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args())
