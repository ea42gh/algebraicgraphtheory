"""Classify report-only changes, check documentation, and validate the CI aggregate.

Uses only the standard library so the lightweight jobs need no project install.
"""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import string
import subprocess
from urllib.parse import unquote, urlsplit

HEAVY = ('compatibility', 'browser-interactions', 'camera-javascript', 'browser-coverage')
SHA = re.compile(r'[0-9a-f]{40}')
# Test-consumed Markdown, including headings opened by the status navigation test.
# Add new consumers and update the inventory regression in the same code change.
SEMANTIC_MARKDOWN = frozenset({
    'docs/viewer-api.md', 'docs/viewer-status.md',
    'docs/viewer-falsy-cleanup-plan.md', 'docs/viewer-falsy-cleanup-results.md',
    'docs/viewer-falsy-cleanup-review.md', 'docs/viewer-compatibility.md',
    'docs/archive/viewer-handoffs.md',
})


def git(root, *args):
    return subprocess.run(['git', *args], cwd=root, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=30).stdout


def report_path(path):
    """Recognize plain Markdown candidates; semantic inputs still require full CI."""
    p = PurePosixPath(path)
    return (p.parts[:1] == ('docs',) and p.suffix == '.md' and str(p) == path
            and all(not part.startswith('.') for part in p.parts)
            and not any(ord(c) < 32 or c == '\\' for c in path))


def classify(root, event_name, event, source):
    """Unknown ranges and unsupported changes always retain the full matrix."""
    root = Path(root)
    actual = git(root, 'rev-parse', 'HEAD').decode().strip()
    result = dict(source=actual, mode='full', reason='unsupported event or range',
                  base=None, head=None, files=[], docs=[])
    try:
        if not SHA.fullmatch(source or '') or source != actual:
            return result
        if event_name == 'workflow_dispatch':
            result['reason'] = 'manual dispatch requires full qualification'
            return result
        if event_name == 'push':
            base, head = event.get('before'), event.get('after')
            if head != source:
                return result
        elif event_name == 'pull_request':
            pr = event['pull_request']
            base, head = pr['base']['sha'], pr['head']['sha']
        else:
            return result
        if not all(isinstance(s, str) and SHA.fullmatch(s) and s != '0'*40 for s in (base, head)):
            return result
        for revision in (base, head):
            git(root, 'cat-file', '-e', revision + '^{commit}')
        if event_name == 'pull_request':
            base = git(root, 'merge-base', base, head).decode().strip()
        result.update(base=base, head=head)
        raw = git(root, 'diff', '--raw', '--no-abbrev', '--no-renames', '-z', base, head)
        fields = raw.split(b'\0')
        if fields[-1] != b'' or (len(fields)-1) % 2:
            return result
        eligible = True
        for index in range(0, len(fields)-1, 2):
            metadata = fields[index].decode('ascii').split()
            path = fields[index+1].decode('utf-8')
            if len(metadata) != 5:
                return result
            old_mode, new_mode, _, _, status = metadata
            old_mode = old_mode.removeprefix(':')
            result['files'].append(path)
            regular = new_mode == '100644' and old_mode in ('000000', '100644') and status in ('A', 'M')
            if report_path(path) and regular:
                result['docs'].append(path)
                if path in SEMANTIC_MARKDOWN:
                    eligible = False
                bodies = [git(root, 'cat-file', 'blob', head + ':' + path)]
                if old_mode == '100644':
                    bodies.append(git(root, 'cat-file', 'blob', base + ':' + path))
                for body in bodies:
                    if b'\0' in body:
                        eligible = False
                    try:
                        body.decode('utf-8')
                    except UnicodeError:
                        eligible = False
            else:
                eligible = False
        result['files'].sort()
        result['docs'].sort()
        if eligible and result['files']:
            result.update(mode='docs', reason='only ordinary report Markdown added or modified')
        else:
            result['reason'] = 'full qualification required by changed inputs or empty diff'
        return result
    except (KeyError, TypeError, UnicodeError, subprocess.SubprocessError):
        result.update(mode='full', reason='comparison unavailable; full qualification required')
        # An incomplete scope cannot be used to claim documentation validation.
        result['docs'] = []
        return result


def link_destination(line, start):
    """Scan one destination without confusing balanced parentheses with link closure."""
    angle = line[start:start+1] == '<'
    index = start + int(angle)
    depth = 0
    destination = []
    while index < len(line):
        char = line[index]
        if char == '\\' and index+1 < len(line) and line[index+1] in string.punctuation:
            destination.append(line[index+1])
            index += 2
            continue
        if angle:
            if char == '>':
                return ''.join(destination)
            if char == '<':
                return None
        else:
            if char.isspace() or ord(char) < 32 or (char == ')' and depth == 0):
                break
            if char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
        destination.append(char)
        index += 1
    if angle or depth or not destination:
        return None
    return ''.join(destination)


def markdown_targets(text):
    """Extract common local inline/reference links; not a full Markdown renderer."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if match:
            marker = match[1]
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if fence:
            continue
        if re.match(r'^(<<<<<<< |>>>>>>> )', line):
            yield number, None
        line = re.sub(r'(`+).*?\1', '', line)
        patterns = (r'\[[^\]\n]+\]\(\s*', r'^\s{0,3}\[[^\]]+\]:\s*')
        for pattern in patterns:
            for match in re.finditer(pattern, line):
                target = link_destination(line, match.end())
                if target is not None:
                    yield number, target


def check_documentation(root, report):
    root = Path(root).resolve()
    if report.get('source') != git(root, 'rev-parse', 'HEAD').decode().strip():
        raise ValueError('classification source does not match checked-out head')
    if report.get('mode') not in ('docs', 'full'):
        raise ValueError('unknown classification mode')
    paths = report.get('docs')
    if not isinstance(paths, list) or not all(isinstance(p, str) and report_path(p) for p in paths):
        raise ValueError('invalid documentation scope')
    files = report.get('files')
    if not isinstance(files, list) or not all(isinstance(p, str) for p in files):
        raise ValueError('invalid changed-file scope')
    if paths != sorted(set(paths)) or not set(paths) <= set(files):
        raise ValueError('inconsistent documentation scope')
    if report['mode'] == 'docs' and (not paths or paths != report.get('files')):
        raise ValueError('documentation mode must cover every changed path')
    if report['mode'] == 'docs' and any(p in SEMANTIC_MARKDOWN for p in paths):
        raise ValueError('semantic Markdown requires full qualification')
    errors = []
    for name in paths:
        path = root / name
        if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
            errors.append(name + ': unsupported documentation file')
            continue
        try:
            text = path.read_bytes().decode('utf-8')
        except UnicodeError:
            errors.append(name + ': expected UTF-8')
            continue
        if '\0' in text or not text.endswith('\n'):
            errors.append(name + ': NUL byte or missing terminal newline')
        for number, line in enumerate(text.splitlines(), 1):
            suffix = line[len(line.rstrip(' \t')):]
            if suffix not in ('', '  '):
                errors.append(f'{name}:{number}: trailing whitespace')
        for number, target in markdown_targets(text):
            if target is None:
                errors.append(f'{name}:{number}: unresolved conflict marker')
                continue
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            local = unquote(url.path)
            destination = (root / local.lstrip('/') if local.startswith('/') else path.parent / local).resolve()
            if not destination.is_relative_to(root) or not destination.exists():
                errors.append(f'{name}:{number}: missing or outside-repository local link {target}')
    return dict(source=report['source'], mode=report['mode'], checked_files=paths, errors=errors)


def check_gate(full, needs):
    """Only the exact successful role set can authorize a head check."""
    roles = ('changes', 'documentation', *HEAVY)
    if full not in ('true', 'false') or not isinstance(needs, dict) or set(needs) != set(roles):
        raise ValueError('missing classification or dependency roles')
    for role in roles:
        expected = 'skipped' if full == 'false' and role in HEAVY else 'success'
        if not isinstance(needs[role], dict):
            raise ValueError(f'{role}: invalid dependency result')
        if needs[role].get('result') != expected:
            raise ValueError(f'{role}: expected {expected}, got {needs[role].get("result")}')
    return 'full' if full == 'true' else 'docs'


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('classify', 'docs', 'gate'))
    parser.add_argument('--report', default='build/ci-changes.json')
    parser.add_argument('--output', default='build/ci-documentation.json')
    args = parser.parse_args()
    root = Path.cwd()
    if args.command == 'classify':
        try:
            event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf-8'))
        except (KeyError, OSError, ValueError):
            event = {}
        report = classify(root, os.environ.get('GITHUB_EVENT_NAME'), event, os.environ.get('GITHUB_SHA'))
        write_json(args.report, report)
        output = os.environ.get('GITHUB_OUTPUT')
        if output:
            with open(output, 'a', encoding='utf-8') as stream:
                stream.write('full=' + ('false' if report['mode'] == 'docs' else 'true') + '\n')
        print(json.dumps(report))
    elif args.command == 'docs':
        scope = json.loads(Path(args.report).read_text(encoding='utf-8'))
        full = os.environ.get('CI_FULL')
        if full not in ('true', 'false') or scope.get('mode') != ('docs' if full == 'false' else 'full'):
            raise ValueError('classification output and artifact disagree')
        report = check_documentation(root, scope)
        write_json(args.output, report)
        print(json.dumps(report))
        if report['errors']:
            raise SystemExit(1)
    else:
        mode = check_gate(os.environ.get('CI_FULL'), json.loads(os.environ['CI_NEEDS']))
        text = f'Viewer CI passed: {mode} validation.\n'
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
                stream.write(text)
        print(text, end='')


if __name__ == '__main__':
    main()
