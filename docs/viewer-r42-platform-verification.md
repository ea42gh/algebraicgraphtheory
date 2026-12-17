# R42: hosted and deployed-platform verification

R42 remains a conditional release gate. Hosted runner execution, screen-reader
speech and native GPU accounting are independent checks. Local/container passes
cannot replace a hosted run, axe cannot establish spoken announcements, and
canvas removal cannot establish zero graphics allocation.

## Implementation

The required browser CI matrix now covers Chromium and WebKit on both pinned
Python/dependency endpoints: four browser jobs, two compatibility jobs and the
JavaScript job. Existing checks remain required. WebKit jobs also install the
Chromium shell used by the browser benchmark subprocess regressions.

The browser suite accepts `--viewer-url` to borrow a running Panel app without
starting or stopping it. `--native-gpu` preserves caller launch options and avoids
forcing SwiftShader in Chromium. Other engines receive no Chromium flags. URL
validation rejects queries/fragments because dimension-specific tests own those
parameters. Eight regressions cover configuration and server ownership.

Native minimum-stack Edge exposed white primary-button text on Panel's light blue
background (3.63:1). Viewer-owned shadow-root styles now use a darker primary blue;
normal text must meet 4.5:1. Hover/active states retain contrast. This is scoped to
owned roots and removed by the existing accessibility disposal path. A computed
style browser regression checks General and Camera actions in both dimensions.

`notebooks/viewer_r42_platforms.ipynb` exercises three independent lifecycles per
dimension, settings restoration and repeated close/cleanup. It uses installed
imports, explicit benchmark node ordering and cleared outputs. Camera angles use
numerical tolerance for degree/radian roundoff; other saved fields compare exactly.

## Reproduction

Run normal browser coverage in each pinned environment:

```sh
python -m playwright install --with-deps chromium webkit
python -m pytest tests/browser --ui --browser chromium
python -m pytest tests/browser --ui --browser webkit
```

Start the test fixture using the selected server environment, then run native
Edge from the Windows test environment against its loopback endpoint:

```powershell
python -m panel serve tests/browser/app.py --address 127.0.0.1 --port 8897
python -m pytest tests/browser --ui --browser chromium --browser-channel msedge --headed --native-gpu --viewer-url http://127.0.0.1:8897/app -k "not browser_benchmark_memory and not remote_benchmark"
```

The two excluded cases launch their own benchmark subprocess/browser/server;
they are covered separately on the pinned Linux endpoints. They do not become
native Edge checks by changing pytest's channel. Label this subset accurately.
For native lifecycle accounting use the documented browser benchmark driver with
`--visible --rendering hardware --executable-path` and `--server-url` against
`scripts/viewer_benchmark_app.py`, plus `--memory-cycles 5`. Keep disposal/forced-GC
observations separate from timing claims and retain actual server metadata.

## Observations and blockers

The results below identify actual tested versions, failures and remaining gates.
Raw machine-generated logs, traces and JSON stay under ignored `build/quality/`;
this report retains the relevant observations without committing generated output.

Hosted preflight on 2026-12-17: pipeline
[3214672359](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3214672359)
for `aa7abbf5040b76fdeeb5a961100781b24978d9c4` failed before execution. All five
then-configured jobs report `ci_quota_exceeded`, with no assigned runner and no
start time. Restoring quota or an eligible runner is a project-owner action.
No billing, runner registration or required-check weakening was attempted.


### Test platforms

Verification date: 2026-12-17. Linux services ran in isolated ARM64 Docker
containers on this Windows ARM64 host; a task-only TCP bridge exposed each selected
service on loopback. Native Edge ran on Windows against those actual service
stacks, rather than relabeling the Windows Python environment as minimum/current.
Browser reports retain the server's own metadata. The host is Windows 11 Home
10.0.26300, ARM64. Installed Narrator is 10.0.26100.10075; that is an availability
observation, not a spoken-output test result.

| Endpoint | Python | Panel | Param | Python Plotly | Bokeh | Frontend Plotly |
| --- | --- | --- | --- | --- | --- | --- |
| Minimum | 3.11.18 | 1.7.5 | 2.1.0 | 5.24.0 | 3.5.2 | 3.0.1 |
| Current | 3.15.3 | 1.11.2 | 2.5.0 | 7.2.0 | 3.10.2 | 3.1.0 |

Additional-engine tests use Playwright 1.66 WebKit 27.2/WPE build 2405 on Linux
ARM64. This is not a Safari/macOS certification. Native Edge 159 reports ANGLE
Qualcomm Adreno X1-85 / Direct3D11, with the document visible. Native lifecycle
workloads use 1,000 nodes, 2,000 edges and eight styles, two warmup cycles and five
measured mount/update/close cycles per dimension. Sampling/forced-GC runs are for
cleanup evidence, not matched performance claims; concurrent verification was
running and no new latency target is claimed.

### Regression and notebook evidence

Both pinned environments pass all **1,533 Python tests**. Shipped JavaScript tests
pass **50/50**. All **37 notebook/template sources** validate on Windows and both
pinned stacks. The new R42 notebook executes successfully in fresh kernels on
both pinned stacks and the running course container's `graph-gsp-colors` kernel.
Six settings/lifecycle iterations pass in each execution.

Broadening engine coverage exposed publication-counter test races. Plotly state
and test diagnostics arrive in separate transport updates: seeing a changed plot
does not guarantee the diagnostic message has arrived. Uniform-edge and linked
projection assertions now wait for the exact expected publication count; geometry
checks wait for accepted arrow state before recording the baseline, and wait for
the exact recovery count. Invalid edits must still preserve the baseline counter
and arrows. No extra publications are allowed or masked by greater-than checks.
The affected current WebKit subset passes 8 cases; the minimum subset including
linked-control cases passes 14 cases after synchronization.

### Browser suite outcomes

| Run | Result |
| --- | --- |
| Current Linux Chromium, full suite | 147 passed |
| Current Linux WebKit/WPE, full final suite | 143 passed, 4 failed |
| Minimum Linux WebKit/WPE, full final suite | 143 passed, 4 failed |
| Minimum Linux Chromium, affected controls plus benchmark subprocess/ownership | 16 passed, 131 deselected |
| Current Windows Edge, hardware rendering, deployed current server | 131 passed, 14 failed, 2 deselected |
| Minimum Windows Edge initial full selected run | 127 passed, 16 failed, 2 deselected |
| Minimum Windows Edge focused rerun after contrast correction | 5 passed, 14 failed, 128 deselected |

Initial full WebKit runs before synchronization reported 136 passed/9 failed on
current and 135 passed/10 failed on minimum, using the then-145-case suite. Both
final 147-case runs retain exactly four failures: Nodes and Edges keyboard
inventories in each dimension skip native color-picker inputs. Those checks remain
required and unskipped. The added contrast cases pass on both engines/stacks.

The native current run's 14 failures are the 12 tab inventory final focus-outline
assertions and the two tab-navigation final focus-outline assertions. The minimum
focused rerun has the same 14 focus failures; it passes both new primary-contrast
cases and the three selected camera-history cases. Two camera-history failures
from the initial minimum run did not reproduce on that rerun; this narrower result
does not establish sustained reliability. Rerun counts are not added as if they
were independent passing coverage. The two native deselections are the separate
benchmark subprocess cases, verified on Linux rather than silently skipped.

### Native accessibility and speech blocker

Native minimum Edge initially failed primary-action contrast at 3.63:1. The darker
style regression passes after the fix. Automated headed keyboard tests still
report missing focus outlines; an isolated headless Edge diagnostic computes the
expected 2px blue outline. Native OS keyboard input in the task-only minimum
window visibly moves General to Signal with the blue focus outline. On the
current endpoint, Camera to Nodes and Tab to Show nodes also visibly display blue
focus. UIA's reported focused element remains the address bar despite those visual
changes; resolving that instrumentation disagreement is part of native acceptance. This manual
observation is narrower than a passing automated control inventory. The fixture
now explicitly requests foreground via Playwright `page.bring_to_front()`; this
does not warrant treating remaining native failures as passing.

Actual speech verification is **blocked**. The system loopback capture tool
returned: "Computer audio recording requires a model that supports audio input".
It failed before Narrator launch. Narrator was initially off and remains off;
system volume/mute were not changed. No spoken output was heard, transcribed or
certified on either stack. UI Automation labels and axe results are separate
evidence and cannot substitute for this acceptance step.

A human/audiocapable session must run Windows Narrator against each endpoint and
retain observations for control names/values, tab and slider keyboard navigation,
invalid literal feedback and correction, settings upload, keyboard Save Setting
download, camera SAVE/RESTORE and remount/close histories. Focus must follow the
user's edit without unexpected jumps or stale announcements.


### Native lifecycle accounting

Both endpoints, after each forced-GC close: all five cycles in each dimension
report `closed=true`, instrumentation detached, zero visible canvases and no
browser script errors. Each endpoint's three measured renderer/GPU process IDs were absent
when checked after the isolated benchmark browser closed.

| Endpoint/dimension | Post-GC JS heap used, bytes | Owned GPU shared-use counter, bytes | Dedicated-use counter, bytes |
| --- | --- | --- | --- |
| Minimum 2D | 20,765,068–21,040,076 | 200,241,152–211,521,536 | 0 |
| Minimum 3D | 20,900,604–20,929,036 | 200,867,840–208,588,800 | 0 |
| Current 2D | 21,633,676–21,643,760 | 198,631,424–211,333,120 | 0 |
| Current 3D | 21,903,480–21,937,740 | 189,136,896–214,315,008 | 0 |

These are observed ranges over five cycles after two warmups, not proof of no
long-duration leak. GPU process counters include driver/browser caches and other
contexts owned by that process. The driver deliberately leaves viewer-exclusive
`gpu_memory_bytes` unavailable; a zero dedicated counter is not zero GPU memory
on this shared-memory Adreno system. Nonzero process residency after viewer close
is retained as evidence, not relabeled as released viewer allocation.

## Remaining acceptance work, in order

1. Project owner restores hosted quota or an eligible runner. Run all seven
   required jobs on the candidate SHA, retain artifacts and resolve failing jobs.
   Do not substitute local results or make failures optional.
2. Diagnose native headed focus automation with an actually foreground task
   window and real OS keyboard input. Cover every tab/control in both dimensions
   against both servers; require consistent visible focus, fresh tab selection
   and camera/settings histories. Keep the current failing assertions. The
   minimum Signal tab also visibly overflowed its fixed-height area into the
   fixture's following controls; constrain long-tab content and add viewport
   checks before claiming layout acceptance.
3. Provide a keyboard-operable color-entry alternative or explicitly settle the
   supported-platform policy for Linux WebKit/WPE. Its native `input[type=color]`
   controls are skipped during Tab traversal despite `tabIndex=0`: Node color,
   Text color and Edge color. Preserve shared settings/update ownership and test
   entry, validation, focus, exact publication counts and recovery on both stacks.
   Do not silently drop these controls from the accessibility inventory.
4. Complete actual Narrator spoken histories in a human/audiocapable session on
   both endpoints, including invalid input, correction, settings load/download,
   SAVE/RESTORE and cleanup. Record reader/OS/browser versions and observed
   announcements. Current UIA/axe observations do not close this gate.
5. Extend native lifecycle sampling to longer sessions and investigate retained
   process allocations with platform graphics tooling if viewer-exclusive release
   is required. Keep heap, DOM, native residency and GPU accounting distinct, and
   verify all owned processes exit after the final isolated browser close.

R42 remains open until the hosted and platform gates actually pass. The contrast
fix and added tooling are implemented; unresolved acceptance must not be reported
as a completed release or used to increase the existing release rating.


Verification cleanup: the task-only native browser windows and loopback bridges
were closed, owned Panel processes stopped, and both compatibility containers
returned to their initial stopped state. The running course container and its
existing user kernels remain running. No generated logs, executed outputs, memory
JSON, traces or screenshots are committed.


Post-push hosted verification: implementation commit
`8898fff3fa73e98a6bba616f439b02e312357e1b` created pipeline
[3214842234](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3214842234).
All **seven** configured jobs failed before execution with `ci_quota_exceeded`;
each has `runner=null` and `started_at=null`. This confirms that GitLab expanded
the new engine matrix, but no hosted Python, browser, JavaScript, notebook or
package check ran and no passing hosted artifacts were produced.


R43 follow-up: the [keyboard/focus repair](viewer-r43-keyboard-focus.md) supplies
keyboard color-entry equivalents and stronger focus rings, with regressions for
both dependency endpoints. That report supersedes the corresponding four WebKit
and fourteen native focus failures above. Other R42 release gates, including
hosted execution and spoken accessibility, remain separate and open.


R44 follow-up: [the Signal viewport repair](viewer-r44-signal-overflow.md) addresses
the observed Signal controls overflowing into following application content. The
report records real clipping/hit-testing, keyboard/pointer access and resize/load
checks on both dependency stacks. Hosted execution and spoken accessibility remain
separate release gates.
