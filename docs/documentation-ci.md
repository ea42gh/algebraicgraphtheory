# Documentation and full CI paths

GitHub runs the workflow on every push and pull request. Ordinary report-only changes receive real `changes`, `documentation` and `viewer-ci` head checks, without a commit-message skip. The `viewer-ci` aggregate is the stable check an owner can choose to require. This change does not configure branch protection or other repository permissions.

## Classification

`scripts/check_ci_changes.py classify` uses Git history rather than a truncated API file list. Pushes compare the complete before/head range; pull requests compare the base/head merge base to the PR head. All object IDs are validated and Git is invoked through argument arrays with NUL-delimited paths. Full checkout history makes ordinary comparisons available.

Only added or modified, ordinary non-executable UTF-8 Markdown under docs/ is eligible for the light path. Hidden/noncanonical paths, renames, deletions, type/executable/symlink changes and binary content select the full path. So do code, tests, notebooks, README/package description, dependencies, packaging, CI configuration, unknown paths, empty/unavailable ranges, initial branch pushes and manual dispatch. This narrow whitelist deliberately prefers extra validation over omitting code checks.

The classification report records its actual checkout source, comparison endpoints, changed files, documentation scope, mode and reason. Missing or failed classification cannot produce a green aggregate. A missing output retains the heavy-job path; the aggregate still rejects the failed classifier. The documentation job also checks that the output flag and artifact mode agree and that the report belongs to its checkout.

## Documentation validation

The standard-library checker validates changed eligible Markdown for UTF-8, NUL bytes, newline/trailing-whitespace policy, conflict markers outside fenced examples and common inline/reference local file-link targets. Two trailing spaces are permitted for Markdown line breaks. Fenced examples and inline code are excluded from link parsing; external URLs are not fetched. Anchor validity, every Markdown construct, remote link health and incoming links from unchanged files are not claimed. This is lightweight report validation, not a complete documentation build or renderer.

A source-labelled `ci-changes` artifact and `ci-documentation` report are retained for seven days. The docs job runs on full changes too, validating its available changed-report scope. A forced full comparison with no known documentation scope still runs every full-matrix role.

## Full validation and head status

The existing Python minimum/current matrix, eight browser shards, Node suites, exact-source coverage gate, pins, timeouts and evidence retention remain intact. GitLab keeps its existing full validation pipeline. The conditional routing is GitHub-only; shared heavy commands and environments remain checked for parity.

The always-running `viewer-ci` aggregate requires successful classification and documentation validation. Full mode additionally requires every heavy role and browser coverage to succeed. Documentation mode requires their intentional skipped result. Failed, cancelled, missing, unexpected or partially skipped dependencies cannot yield success. Workflow triggers are not filtered by paths and no job uses continue-on-error. Skipped heavy jobs are not represented as executed coverage.

Owners adopting required checks should choose the aggregate rather than require every conditional matrix job. A successful documentation-head check establishes the documentation path for that head, not a new execution of the full runtime suite. The last full implementation qualification remains source-labelled. A manual dispatch always forces full qualification when an exact full head check is desired.

## Verification and publication

See the [implementation plan](documentation-ci-plan.md) and [results](documentation-ci-results.md). The implementation's workflow/script/test changes must trigger the full matrix. After it passes, a normal results-only documentation push demonstrates the fast path and its aggregate head status. Neither publication uses a skip directive. Root dependency and viewer behavior changes are outside this task.
