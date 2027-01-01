# Documentation and full CI paths

GitHub runs the workflow on every push and pull request. Ordinary report-only changes receive real `changes`, `documentation` and `viewer-ci` head checks, without a commit-message skip. The `viewer-ci` aggregate is the stable check an owner can choose to require. This change does not configure branch protection or other repository permissions.

## Classification

`scripts/check_ci_changes.py classify` uses Git history rather than a truncated API file list. Pushes compare the complete before/head range; pull requests compare the base/head merge base to the PR head. All object IDs are validated and Git is invoked through argument arrays with NUL-delimited paths. Full checkout history makes ordinary comparisons available.

Only added or modified, ordinary non-executable UTF-8 Markdown under docs/ is eligible for the light path. Hidden/noncanonical paths, renames, deletions, type/executable/symlink changes and binary content select the full path. So do code, tests, notebooks, README/package description, dependencies, packaging, CI configuration, unknown paths, empty/unavailable ranges, initial branch pushes and manual dispatch. The semantic-input inventory below further restricts this whitelist. Unknown non-Markdown paths retain full checks.

Markdown used by semantic checks requires the full matrix even when its generic link/format validation passes. The explicit `SEMANTIC_MARKDOWN` inventory covers:

| Input | Existing consumer |
| --- | --- |
| docs/viewer-api.md | Public method/property inventory in Python integration tests |
| docs/viewer-status.md | R140 link roles, R148 qualification wording and browser heading/navigation |
| docs/viewer-falsy-cleanup-plan.md | Status navigation browser test: destination heading |
| docs/viewer-falsy-cleanup-results.md | Status navigation browser test: destination heading |
| docs/viewer-falsy-cleanup-review.md | Status navigation browser test: destination heading |
| docs/viewer-compatibility.md | Status navigation browser test: destination heading |
| docs/archive/viewer-handoffs.md | Status navigation browser test: destination heading |

These files stay in changed-Markdown QA on full runs. A docs-mode artifact naming any of them is rejected. The consumer-inventory regression resolves the status page's actual role targets, so changing a target to an unprotected page fails full CI. New Markdown consumers must extend this inventory and its regressions in the same code change. This is explicit dependency policy, not automatic inference. Root README/AGENTS/CONTRIBUTING and package-description inputs already select full checks. No executable consumer was found in the default notebook code cells, library or verification scripts; prose links alone do not make every referenced report a semantic input.

The classification report records its actual checkout source, comparison endpoints, changed files, documentation scope, mode and reason. Missing or failed classification cannot produce a green aggregate. A missing output retains the heavy-job path; the aggregate still rejects the failed classifier. The documentation job also checks that the output flag and artifact mode agree and that the report belongs to its checkout.

## Documentation validation

Classification and gating use only the standard library. Documentation QA uses markdown-it-py in its CommonMark preset to obtain link/image destinations and reference definitions. The root dev requirement declares the tool; ci/requirements-docs.txt fixes the same parser/mdurl versions already resolved in both compatibility stacks, with universal-wheel SHA-256 hashes. The docs job creates build/docs-ci and installs only that two-package lock. It does not install or import the viewer. A parser install/import failure fails documentation validation and the aggregate; there is no fallback parser.

The checker validates changed eligible Markdown for UTF-8, NUL bytes, newline/trailing-whitespace policy, conflict markers outside code blocks, and local target existence/containment. CommonMark handles nested labels, entity references, escaped markers, non-breaking spaces, destination parentheses, optional titles, images and code exclusions. Accepted unused reference definitions are checked too. Each distinct target URL is checked once; diagnostic lines identify the containing parsed block or reference definition rather than every inline occurrence. Two trailing spaces are permitted for Markdown line breaks.

Conflict scanning and formatting diagnostics share the parser's physical-line policy: CRLF and lone CR normalize to LF; Unicode LS/PS, NEL, vertical tab and form feed remain characters within a line. This keeps code-block ranges aligned without rejecting Unicode prose. Terminal-LF policy is checked against the original text: LF/CRLF endings pass, while a lone-CR file ending is still rejected.

Raw HTML hrefs, plugins/GFM extensions, anchor validity, remote link health and incoming links from unchanged files are not validated. External URLs are never fetched. This is target/format QA using a standard parser, not a complete documentation build or a claim that every link is healthy. This tooling choice supersedes the earlier all-standard-library validator goal to retire the custom link lexer; classification/gating retain their no-install behavior.

A source-labelled `ci-changes` artifact and `ci-documentation` report are retained for seven days. The docs job runs on full changes too, validating its available changed-report scope. A forced full comparison with no known documentation scope still runs every full-matrix role.

## Full validation and head status

The existing Python minimum/current matrix, eight browser shards, Node suites, exact-source coverage gate, pins, timeouts and evidence retention remain intact. GitLab keeps its existing full validation pipeline. The conditional routing is GitHub-only; shared heavy commands and environments remain checked for parity.

The always-running `viewer-ci` aggregate requires successful classification and documentation validation. Full mode additionally requires every heavy role and browser coverage to succeed. Documentation mode requires their intentional skipped result. Failed, cancelled, missing, unexpected or partially skipped dependencies cannot yield success. Workflow triggers are not filtered by paths and no job uses continue-on-error. Skipped heavy jobs are not represented as executed coverage.

Owners adopting required checks should choose the aggregate rather than require every conditional matrix job. A successful documentation-head check establishes the documentation path for that head, not a new execution of the full runtime suite. The last full implementation qualification remains source-labelled. A manual dispatch always forces full qualification when an exact full head check is desired.

## Verification and publication

See the original [implementation plan](documentation-ci-plan.md) and [results](documentation-ci-results.md), followed by the [review corrections plan](documentation-ci-remediation-plan.md) and [correction results](documentation-ci-remediation-results.md), then the [parser/test ownership plan](documentation-ci-parser-plan.md) and [results](documentation-ci-parser-results.md). The implementation's workflow/script/test changes must trigger the full matrix. After it passes, a normal results-only documentation push demonstrates the fast path and its aggregate head status. Neither publication uses a skip directive. Root dependency and viewer behavior changes are outside this task.

The [line-coordinate plan](documentation-ci-lines-plan.md) and [results](documentation-ci-lines-results.md) record the Unicode/conflict regression and fix.
