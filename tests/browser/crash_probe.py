"""Isolated Chromium renderer-crash negative qualification for the frontend guard.

CDP is Chromium-specific. This subprocess avoids nesting Playwright event loops
inside pytest's synchronous browser fixtures; it does not qualify WebKit crashes.
"""
import argparse
import asyncio
import json
from pathlib import Path
import runpy

from playwright.async_api import Error, async_playwright


async def probe(output, existing_page):
    recorder_type = runpy.run_path(str(Path(__file__).with_name('conftest.py')))['_FrontendErrors']
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(args=['--no-sandbox'])
        try:
            context = await browser.new_context()
            page = await context.new_page() if existing_page else None
            recorder = recorder_type(context, f'chromium-renderer-crash-existing={existing_page}')
            if page is None:
                page = await context.new_page()
            await page.goto('data:text/html,<title>Controlled renderer crash</title>')
            crashed = asyncio.get_running_loop().create_future()
            def observed(*args):
                if not crashed.done():
                    crashed.set_result(True)
            page.on('crash', observed)
            cdp = await context.new_cdp_session(page)
            command = asyncio.create_task(cdp.send('Page.crash'))
            try:
                await asyncio.wait_for(crashed, 10)
            finally:
                await asyncio.wait_for(context.close(), 10)
                results = await asyncio.wait_for(asyncio.gather(command, return_exceptions=True), 10)
                page.remove_listener('crash', observed)
            error = results[0]
            if isinstance(error, BaseException):
                if not isinstance(error, Error) or not any(word in str(error).lower() for word in ('closed', 'crashed')):
                    raise error
            assert crashed.done() and not crashed.cancelled(), 'Independent crash event was not observed'
            try:
                recorder.finish(output)
            except AssertionError as error:
                assert 'Renderer crashed' in str(error), str(error)
            else:
                raise AssertionError('Renderer crashed but frontend validation passed')
            report = json.loads(output.read_text(encoding='utf-8'))
            assert report['closed'] and [item['event'] for item in report['errors']] == ['crash'], report
            assert not recorder.pages and recorder.context is None
            print(json.dumps(dict(engine='chromium', crash_observed=True, guard='rejected', report=report)))
        finally:
            await asyncio.wait_for(browser.close(), 10)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--existing-page', action='store_true')
    args = parser.parse_args()
    asyncio.run(probe(args.output, args.existing_page))
