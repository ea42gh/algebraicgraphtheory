"""Owned Panel test server with an acknowledged, bounded shutdown protocol."""
import argparse
import asyncio
from pathlib import Path
import sys
from threading import Thread
import traceback

import panel as pn


async def shutdown_server(server, *, timeout=8):
    """Let peer-close callbacks finish before Bokeh detaches their sessions."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while any(session.connection_count for session in server.get_sessions()):
        if loop.time() >= deadline:
            raise TimeoutError("Browser connections did not disconnect before server shutdown")
        await asyncio.sleep(.01)
    server.unlisten()
    stop_async = getattr(server, 'stop_async', None)
    if stop_async is not None:
        await stop_async()
    else:
        server.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--expiration-ms', type=int)
    args = parser.parse_args()
    options = {}
    if args.expiration_ms is not None:
        options.update(check_unused_sessions_milliseconds=100,
                       unused_session_lifetime_milliseconds=args.expiration_ms)
    app = Path(__file__).with_name('app.py')
    server = pn.serve({'/app': str(app)}, address='127.0.0.1', port=args.port,
                      show=False, start=False, num_procs=1, **options)
    server.start()
    errors = []
    completed = False

    async def finish():
        nonlocal completed
        try:
            await shutdown_server(server)
        except BaseException as error:
            errors.append(error)
            traceback.print_exc()
        else:
            completed = True
            print('Browser test server shutdown complete: connections=0', flush=True)
        finally:
            server.io_loop.stop()

    def receive_shutdown():
        # EOF also retires the owned server if its parent process disappears.
        sys.stdin.readline()
        server.io_loop.add_callback(finish)

    Thread(target=receive_shutdown, daemon=True).start()
    try:
        server.io_loop.start()
    except BaseException as error:
        errors.append(error)
        traceback.print_exc()
    if errors or not completed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
