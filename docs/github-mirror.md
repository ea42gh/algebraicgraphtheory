# GitHub mirror and hosted CI

Canonical repository: <https://gitlab.com/ea42gh/algebraicgraphtheory>.
Public mirror: <https://github.com/ea42gh/algebraicgraphtheory>.
Hosted runs: <https://github.com/ea42gh/algebraicgraphtheory/actions>.

The author approved public GitHub visibility during setup. GitLab remains the
canonical origin. GitLab native push mirror 4196443 sends all branches and tags
to GitHub; updates normally arrive within five minutes of a GitLab push. Both
default branches are main. The original rewrite and its CI configuration
live on [codex/viewer-colormap-pipeline](https://github.com/ea42gh/algebraicgraphtheory/tree/codex/viewer-colormap-pipeline).

Push development changes to GitLab. GitHub receives the same commit objects and
history. Keep divergent refs is enabled: accidental GitHub-only changes are
preserved and reported as a mirror error instead of being overwritten. Resolve
such divergence deliberately in the canonical repository. GitHub issues and wiki
are disabled to keep project discussion in one place.

R132–R135 remediation continues on
[codex/viewer-r132-r135](https://github.com/ea42gh/algebraicgraphtheory/tree/codex/viewer-r132-r135).
This separate branch preserved the older rewrite branch's active follow-up run;
canonical pushes and native mirror operation are unchanged.

R136–R138 remediation continues on
[codex/viewer-r136-r138](https://github.com/ea42gh/algebraicgraphtheory/tree/codex/viewer-r136-r138).
The reviewed R132–R135 source completed all seven hosted jobs successfully;
new remediation source is qualified separately at its exact head revision.

## Authentication and operation

The mirror uses an SSH key generated and held by GitLab, with its public key
registered as the GitHub repository's write deploy key (173833690). The GitHub
Ed25519 host key is pinned from GitHub's authenticated metadata endpoint. Mirror
operation needs no personal access token or secret in the repository or Actions
workflow. GitLab's private key stays on GitLab.

Check Settings > Repository > Mirroring repositories in GitLab, or use:

```text
glab api projects/53463241/remote_mirrors/4196443
glab api --method POST projects/53463241/remote_mirrors/4196443/sync
```

A successful update has update_status=finished, last_error=null and a recent
last_successful_update_at. Check branch/tag object IDs with git ls-remote against
both repositories. SSH deploy keys can be revoked from GitHub repository Settings
> Deploy keys; rotate the mirror key through GitLab and replace its public deploy
key when necessary. Local origin remains GitLab; the github remote is available
for inspecting the mirror.

## Full validation and aggregate head status

[viewer-ci.yml](../.github/workflows/viewer-ci.yml) retains the existing GitLab
full validation roles without changing dependency constraints or test commands.
The [documentation CI contract](documentation-ci.md) adds a narrow report-only
path and an always-running `viewer-ci` aggregate head check. Manual dispatch and
code/input changes retain the full matrix:

| Job | Coverage |
| --- | --- |
| changes | Source-labelled complete Git change classification |
| documentation | Changed report Markdown checks on both validation paths |
| viewer-ci | Always-reported aggregate head check for the selected path |
| compatibility x minimum/current | Full Python suites, source notebooks, all notebook executions, source/wheel builds and isolated package smoke |
| browser-interactions x minimum/current x Chromium/WebKit x two shards | Complete partition of the real-browser suite, strict frontend/backend errors, camera/accessibility controls and acknowledged server shutdown |
| browser-coverage | Exact-source receipt validation: all selected cases passed once, no omissions, skips, duplicate cases or incomplete shards |
| camera-javascript | All shipped JS suites on Node 22 |

Python jobs retain the exact version/digest-pinned Linux container images and
constraints used by GitLab. Runtime packages are installed from the root. Git and
CA certificates are prepared before checkout inside the slim containers. Matrix
fail-fast is disabled so an endpoint failure cannot cancel the other endpoints.
Full mode retains every compatibility case and treats failures as blocking.
Report-only mode intentionally skips heavy jobs under the aggregate contract. A newer push on the same ref
cancels a superseded run, keeping the latest-source result authoritative.

Actions use read-only contents permission, commit-pinned checkout/upload-artifact/download-artifact
v6 actions and checkout persist-credentials=false. The workflow runs on push,
pull request and manual dispatch where available. As usual, workflow visibility
and manual dispatch depend on the workflow being present in the relevant/default
branch; ordinary pushes to the active rewrite branch trigger its workflow.

Compatibility and browser artifacts are uploaded even when checks fail, retained
for seven days. They include installed versions, JUnit, package smoke/builds,
executed notebooks, browser failure traces/screenshots and lifecycle/error proof.
Failures before a runner/container starts have no job artifacts. Standard hosted
runner compute is free for public repositories; artifact storage and larger-runner
billing follow [GitHub's policy](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
No larger runners or billing settings are enabled by this setup.

## Verification and limits

Configuration parity checks in tests/test_course_setup.py compare every canonical
validation command, matrix/image pin, required job, artifact path, action SHA and
read-only checkout policy. The workflow also passes actionlint 1.7.12. Initial
mirror synchronization is checked by exact branch/tag ref parity, and a subsequent
GitLab push exercises automatic synchronization and GitHub Actions startup.

Hosted job results and artifacts are the execution evidence; repository creation
or workflow syntax validation alone is not a green CI result. Inspect the linked
Actions run for the tested source revision. GitHub-hosted Linux/virtual graphics
checks do not establish target Windows/macOS, spoken assistive technology,
physical-GPU disposal or representative p95/retained-memory budgets. Existing
R115-R119 review findings remain tracked separately in
[the review](viewer-r111-r114-review.md).


The first hosted run exposed minimum notebook compatibility and browser fixture
failures. They are corrected and the complete seven-job rerun is green at
864983f; see [source-qualified hosted results](github-actions-results.md) for
both dependency stacks, counts, root causes and remaining platform limitations.


R149–R151 continues on
[codex/viewer-r149-r151](https://github.com/ea42gh/algebraicgraphtheory/tree/codex/viewer-r149-r151).
R151 adds sharding after the preceding source's two WebKit jobs exhausted their
60-minute capacity. It preserves timeouts and all runtime/cleanup assertions;
artifact receipt validation runs only after every browser job succeeds. The
current dependency snapshot is refreshed independently of the minimum snapshot.
Consult [the dated results](viewer-r149-r151-results.md) before treating a new run
as qualification. Earlier seven-job results describe historical workflow versions.
