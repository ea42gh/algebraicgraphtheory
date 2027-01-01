# Conflict-marker line-coordinate results

Follow the [plan](documentation-ci-lines-plan.md), [review finding](documentation-ci-parser-review.md) and [current contract](documentation-ci.md). Later qualification entries supersede intermediate pending states.

## Implementation and regression sensitivity

One shared CommonMark line view normalizes CRLF and lone CR to LF without splitting other Unicode characters. Conflict scanning and formatting diagnostics both use it, so their indices agree with parsed code-block exclusions and link/reference positions. The pinned parser, explicit-root helper, semantic inventory, strict gate, dependencies and workflow are unchanged. Unicode prose is preserved; no character blacklist or fallback lexer was introduced. Terminal-newline validation still uses the original text and requires terminal LF (including CRLF).

The 64 new regression cases cover all five additional Python splitlines separators, LF/CRLF/CR, outside markers before/after fences, valid fenced/indented/prose examples, complete unresolved conflicts, formatting/link line numbers, the original newline policy and the actual docs CLI's unsuccessful exit with its retained diagnostics. Byte writes preserve fixture line endings across platforms. **61 cases fail before the fix and three newline-policy controls pass.** Afterward **203 focused checks pass per pinned stack** (13 minimum warnings; none on current), including the existing parser/helper/routing/gate tests and R140 cases. The complete conflict now reports both markers on physical lines 2 and 6; legitimate examples do not invent conflicts.

Evidence is ignored under build/quality/documentation-ci-lines/: before.log and focused-current/minimum.log. Full qualification and publication follow after completion.

## Python and library provenance

The compatibility/browser interpreters come from the pinned official Python base images: minimum 3.12.16 and current 3.15.3. Their standard libraries are included. Project and test/notebook/browser packages are pip-installed from root metadata under the endpoint/browser constraints, not inherited as a scientific stack from the image. Local container image inspection and installed version reports agree with those endpoints. The documentation-only job instead uses runner Python and a separate two-package Markdown venv. See the [compatibility guide](viewer-compatibility.md) for the durable explanation. This change does not alter any image, package version, Python floor or installed environment.
