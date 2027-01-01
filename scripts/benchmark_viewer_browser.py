"""Opt-in Chromium timing/profiles and separate forced-GC memory; no time gates."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.parse import urlencode, urlsplit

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


def windows_native_memory(processes):
    """CDP-owned process residency and Windows GPU accounting, not viewer VRAM.

    This slow OS query belongs only to the separate memory pass. Missing counters
    remain unavailable rather than becoming zero. JSON stdin carries numeric PIDs.
    """
    pids = sorted({int(p['id']) for p in processes if p.get('type') in ('renderer', 'GPU')})
    script = r"""
$taskPids = [int[]](ConvertFrom-Json ([Console]::In.ReadToEnd()))
$taskProcesses = @(Get-Process -Id $taskPids -ErrorAction SilentlyContinue | ForEach-Object {
    @{pid=$_.Id; working_set_bytes=$_.WorkingSet64; private_bytes=$_.PrivateMemorySize64}
})
$taskGpu = $null
$taskError = $null
try {
    $taskSamples = (Get-Counter '\GPU Process Memory(*)\Dedicated Usage','\GPU Process Memory(*)\Shared Usage' -ErrorAction Stop).CounterSamples
    $taskGpu = @($taskSamples | Where-Object {
        $_.InstanceName -match '^pid_(\d+)_' -and $taskPids -contains [int]$Matches[1]
    } | ForEach-Object {
        @{instance=$_.InstanceName; counter=($_.Path -split '\\')[-1]; bytes=$_.CookedValue}
    })
} catch { $taskError = $_.Exception.Message }
@{processes=$taskProcesses; gpu_counters=$taskGpu; error=$taskError} | ConvertTo-Json -Depth 5 -Compress
"""
    result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
        input=json.dumps(pids), capture_output=True, text=True, timeout=30, check=True)
    return json.loads(result.stdout)


def collect_memory(session, browser_session):
    # Intrusive collection is restricted to this separate pass, never timings.
    session.send('HeapProfiler.collectGarbage')
    heap = session.send('Runtime.getHeapUsage')
    dom = session.send('Memory.getDOMCounters')
    processes = browser_session.send('SystemInfo.getProcessInfo')['processInfo']
    result = dict(heap=heap, dom=dom, **native_browser_memory(processes))
    if sys.platform == 'win32':
        result['windows_native_memory'] = windows_native_memory(processes)
    return result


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
    if args.rendering == 'hardware' and not args.visible:
        raise ValueError('Hardware measurements require a visible foreground window')
    output = args.output.resolve(); output.parent.mkdir(parents=True, exist_ok=True)
    server = log = None
    if args.server_url:
        parsed = urlsplit(args.server_url)
        if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.query or parsed.fragment:
            raise ValueError('server-url must be an HTTP(S) app URL without query/fragment')
        base_url = args.server_url.rstrip('/')
        address, port = parsed.hostname, parsed.port or (443 if parsed.scheme=='https' else 80)
    else:
        address = '127.0.0.1'
        with socket.socket() as sock:
            sock.bind((address, 0)); port = sock.getsockname()[1]
        log = output.with_suffix('.server.log').open('w', encoding='utf-8')
        app = Path(__file__).with_name('viewer_benchmark_app.py')
        server = subprocess.Popen([sys.executable, '-m', 'panel', 'serve', str(app),
            '--address', address, '--port', str(port),
            '--unused-session-lifetime', '100', '--check-unused-sessions', '100'], stdout=log, stderr=subprocess.STDOUT)
        base_url = f'http://{address}:{port}/viewer_benchmark_app'
    result = dict(revision=args.revision, environment=environment(), server_url=args.server_url, timings=[], memory=[],
        browser_launch=dict(executable_path=args.executable_path, rendering=args.rendering, visible=args.visible, cpu_sampling=args.profile),
        memory_method='Separate pass, same Chromium page/context; two excluded warm cycles, forced renderer GC after close. Server RSS is uncollected process residency. CDP-scoped native renderer/GPU-process RSS is observed on Linux; GPU allocation bytes remain unavailable.')
    try:
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if server is not None and server.poll() is not None: raise RuntimeError('Panel benchmark server exited; inspect server log')
            try:
                with socket.create_connection((address,port), timeout=.2): break
            except OSError: time.sleep(.1)
        else: raise TimeoutError('Panel benchmark server failed to start')
        with sync_playwright() as pw:
            launch_args = ['--enable-webgl']
            if args.rendering == 'software':
                launch_args += ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox']
            browser = pw.chromium.launch(headless=not args.visible,
                executable_path=args.executable_path, args=launch_args)
            try:
                page = browser.new_page(viewport=dict(width=1280,height=900))
                errors=[]; page.on('pageerror',lambda error: errors.append(str(error)))
                def load(dimension, samples):
                    query=urlencode(dict(nodes=args.nodes, styles=args.styles, dimension=dimension, samples=samples))
                    page.goto(f'{base_url}?{query}')
                    page.locator('.js-plotly-plot:visible').wait_for()
                    page.get_by_role('button',name='Run measured edits',exact=True).wait_for()
                    page.bring_to_front()
                for dimension in (2,3):
                    load(dimension,args.samples)
                    profile_session = page.context.new_cdp_session(page) if args.profile else None
                    if profile_session:
                        profile_session.send('Debugger.enable')
                        profile_session.send('Profiler.enable')
                        profile_session.send('Profiler.start')
                    try:
                        page.get_by_role('button',name='Run measured edge edits' if args.operation == 'edge_edit' else 'Run measured edits',exact=True).click()
                        wait_report(page,args.operation)
                    finally:
                        if profile_session:
                            profile = profile_session.send('Profiler.stop')['profile']
                            output.with_suffix(f'.{dimension}d.cpuprofile').write_text(json.dumps(profile), encoding='utf-8')
                            # Capture source locations after sampling, so anonymous
                            # ReactiveHTML callbacks can be attributed without
                            # patching observers or changing production scripts.
                            scripts = {n['callFrame']['scriptId'] for n in profile['nodes']
                                       if n['callFrame']['scriptId'] != '0'}
                            sources = {key: profile_session.send('Debugger.getScriptSource',
                                       {'scriptId': key})['scriptSource'] for key in sorted(scripts)}
                            output.with_suffix(f'.{dimension}d.sources.json').write_text(
                                json.dumps(sources), encoding='utf-8')
                            profile_session.detach()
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
                                page.get_by_role('button',name='Run measured edge edits' if args.operation == 'edge_edit' else 'Run measured edits',exact=True).click()
                                wait_report(page,args.operation)
                                before=collect_memory(session, browser_session)
                                page.get_by_role('button',name='Close measured viewer',exact=True).click()
                                closed=wait_report(page,closed=True)
                                page.locator('.js-plotly-plot:visible').wait_for(state='hidden')
                                after=collect_memory(session, browser_session)
                                if cycle>=2:
                                    rows.append(dict(cycle=cycle-1,before=before,after=after,
                                        closed=closed['closed'],instrumentation_attached=closed['instrumentation_attached'],
                                        visible_canvases=page.locator('canvas:visible').count(),server_rss_bytes=server_rss(server.pid) if server is not None else None))
                            result['memory'].append(dict(dimension=dimension,cycles=rows))
                    finally:
                        session.detach()
                        browser_session.detach()
                assert not errors, errors
                result['browser_errors']=errors
            finally: browser.close()
    finally:
        if server is not None:
            server.terminate()
            try: server.wait(timeout=10)
            except subprocess.TimeoutExpired: server.kill(); server.wait()
        if log is not None: log.close()
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f'Saved {output}')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server-url',help='Existing benchmark app endpoint; its server lifecycle remains caller-owned')
    parser.add_argument('--operation',choices=('edit','edge_edit'),default='edit',help='Real node or edge palette control to measure')
    parser.add_argument('--nodes',type=int,default=1000)
    parser.add_argument('--styles',type=int,default=8)
    parser.add_argument('--samples',type=int,default=30)
    parser.add_argument('--memory-cycles',type=int,default=10)
    parser.add_argument('--visible',action='store_true')
    parser.add_argument('--executable-path',help='Explicit installed Chromium/Edge executable; defaults to Playwright Chromium')
    parser.add_argument('--rendering',choices=('software','hardware'),default='software')
    parser.add_argument('--profile',action='store_true',help='Separate diagnostic run with CDP CPU sampling; do not compare sampled timings to unsampled runs')
    parser.add_argument('--revision',default='unspecified')
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args())
