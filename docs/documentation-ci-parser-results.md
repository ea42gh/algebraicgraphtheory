# Markdown parser and explicit-root test results

Follow the [plan](documentation-ci-parser-plan.md), [review](documentation-ci-remediation-review.md) and current [CI contract](documentation-ci.md). Later qualification entries supersede intermediate pending states.

## Parser and isolated tooling

The custom link-prefix regex and destination depth scanner are retired. Documentation QA uses markdown-it-py 4.4.0/CommonMark and mdurl 0.1.2, already installed at those versions on both stacks. Root pyproject.toml now declares the parser as dev tooling; the two-wheel hash lock and docs-job-only venv make installation explicit. Classification and gating still work under isolated Python with site packages disabled; the lazy parser import is only used for docs. No viewer runtime requirement, dependency-floor pin or private framework adapter changed.

Nested labels, numeric/named entities, odd/even escape parity, non-breaking spaces and links inside titles follow parsed semantics. Image sources and unused accepted reference definitions remain checked; unique URLs produce one target check. Fenced/indented/inline code does not invent dependencies. Existing formatting, conflict detection, source-labelled artifacts, local containment and head-gate behavior remain. Raw HTML hrefs, plugin extensions, anchors and remote/incoming-link validation remain outside the QA guarantee; block/reference-level diagnostic lines and target deduplication are documented.

Of 24 new parser/tooling cases, **14 failed and 10 passed before the fix**. Afterward **133 focused cases pass per stack** (13 minimum warnings; none on current). The existing broken-target and semantic-routing sensitivity cases remain included. Clean Python 3.12.16 and 3.15.3 venvs installed the two hash-verified wheels and contain only pip, the parser and mdurl. The actual CLI accepts the nested/entity/NBSP valid link, rejects a missing nested-label target, and successfully executes classify/gate with -I -S. There is no viewer install or silent parser fallback in that proof.

The small install adds dependency/network startup to the documentation job. This is an explicit tradeoff to remove the custom lexer, not a viewer-performance improvement or a new runtime download. Missing/corrupt tooling fails validation. Source-labelled hosted timing is pending; no new light-path wall-time figure is claimed.

Evidence remains under ignored build/quality/documentation-ci-parser/: parser-before.log, parser-current/minimum.log, install-current/minimum.log and cli-current/minimum.log. Test-root cleanup, full both-stack qualification and publication are pending at this checkpoint.

## Explicit-root status contract

The existing R140 inventory assertions now live in a single test helper accepting a Path/string root. The real-tree R140 cases and disposable routing histories call that same helper. The module-global __file__ patch and cross-test invocation are removed; the production classifier is unchanged by this refactor.

All four new independent-root cases fail before the helper exists and pass after extraction. They alternate valid/broken/valid roots for README and AGENTS, accept Path/string inputs, and assert that the importing module filename is unchanged. Broken-label routing sensitivity remains intact. **139 focused cases pass per stack** (13 minimum warnings; none on current), including the original R140 entrypoint cases and all parser/CI regressions. Root editable installs were refreshed from pyproject.toml under their existing constraints; both pip checks report no broken requirements and no runtime version was upgraded.

Evidence: helper-before.log and helper-current/minimum.log. Full qualification and exact-source publication follow below after completion.
