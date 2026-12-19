# R93-R96 results and rating

Follow the [ordered plan and per-step evidence](viewer-r93-r96-plan.md) and
[verification notebook](../notebooks/viewer_r93_r96_remediation.ipynb).
Baseline: 1c2721f. Implementation finishes at 4f0ff79. Each step was implemented,
verified and pushed before the next production step.

| Step | Commit | Result |
| --- | --- | --- |
| R93 | e6dba45 | Retired queued generations settle before consulting successor render dependencies. Replacement, active rejection and later updates have regressions. |
| R94 | cb49d48 | Exact primary-parent staged reuse and native retry; explicit recoverable FlexBox reentry rejection; upstream Bokeh grid fix required. |
| R95 | 5b6636d | Opt-in absolute camera snapshots retain one compatible pending promise/payload; generic operations and semantic barriers keep their ordering. |
| R96 | 4f0ff79 | Independent viewport cleanup/native removal, retriable incomplete restoration, exact later ownership, active flag release and terminal native render-state invalidation. |

R94 is complete within its documented capability contract. Column/Row/Tabs/
GridBox/GridSpec support direct reentrant primary publication after mounting.
FlexBox construction-time reentry rejects explicitly and rolls back; retry its
objects after the failed callback returns. Ordinary FlexBox mounting and later
edits work. Transparent FlexBox reentry and Accordion/Card construction-time
mutation remain unsupported; build their contents first or edit afterwards.
A failed Tabs acquisition should be removed/readded before retry to release its
caller-owned tab caches. These limits are explicit in the API and notebook.

## Verification

| Check | Result |
| --- | --- |
| Full Python suites | 2,016 passed per stack during R96 |
| All shipped frontend suites | 169 passed, zero skipped on final assets |
| Final selected browser matrix | 35 passed per stack/engine job: 140 cases across minimum/current and Chromium/WebKit |
| Notebook execution | Companion, lifecycle and signal/camera notebooks executed per step on both stacks; final three rerun after the last JS refinement |
| Notebook/template source validation | 51 cleared sources validate |
| Package/import smoke | Fresh source/wheel builds, isolated wheel environments, dependency checks, installed imports/assets, 2D/3D and cleanup pass per step on both stacks |
| Matched camera burst experiment | Five before/after pairs per stack/engine; 40 samples total; ten relayouts become one with correct final state |

The 35 browser cases are selected affected interactions, not the entire 366-case
browser suite. Final jobs cover eight controlled cleanup-fault combinations,
existing composed retirement, ten container/recovery cases, shared dimensional
cycles, real camera bursts, viewport overlap/rejection and generation replacement.
Frontend/backend guards remain active through context closure; owned servers
acknowledge zero connections on exit. Full Python ran before the final JS-only
terminal-state refinement; shipped JS, all three affected notebooks, package smoke
and both browser jobs were repeated directly for that refinement. Existing
Python/fixture deprecation warnings remain visible.

Endpoint versions: minimum Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24;
current Python 3.15.3 / Panel 1.11.2 / Param 2.5 / Plotly 7.2. Both now require
Bokeh 3.10.2; Python, Panel, Param and Plotly minima did not change.

[Matched timing methodology](viewer-performance.md#r95-bounded-camera-snapshots-2026-12-19)
reports camera burst-drain median reductions of 77-83% in this small held-render
experiment. Structural result identities/pending payload maps are bounded; this
is not a heap-byte claim, a full input-to-paint benchmark, or proof of the existing
100 ms p95 release target. An active operation may finish; generic ordered-command
producers are not promised a globally bounded queue.

Logs, baseline counterexamples, executed notebooks, package reports, version
fingerprints, installed Panel plotly.ts snapshots and frontend/backend records
remain under ignored build/quality/r93-r96-evidence/ and build/quality/r9*-*.
Raw reports include exploratory/failed probes as well as final evidence; do not
interpret every historical file as a passing acceptance record. No generated
outputs were committed. Task-started compatibility containers are stopped;
pre-existing course/build services and unrelated main-checkout edits are preserved.

## Are these dependency workarounds?

R93's promise cycle, R95's stale camera backlog, and R96's incomplete viewport
cleanup/active-setting ownership are defects in viewer-owned code. Their fixes
are our responsibility, not patches for Plotly or HoloViews algorithms.

There is also real framework integration work:

- R94 uses Panel's native rerender handshake for supported parents. A fresh
  Panel-only Markdown reproducer on both stacks still shows two Python items
  becoming one native child without alg_graphs or Plotly. FlexBox has no matching
  handshake, so the contract uses explicit rejection/recovery rather than a new
  private caller-container override.
- Minimum-stack GridSpec teardown exposed Bokeh 3.10.0's missing-child layout
  error. The project now requires the upstream 3.10.2 patch, whose
  [release notes](https://docs.bokeh.org/en/3.10.2/docs/releases.html) identify
  PR 15536's CSS-grid correction. No viewer GridBox patch was added.
- R96's terminal render-state assignment is a localized Panel compatibility
  correction: installed Panel 1.11 native remove purges the container but leaves
  the rendered guard live; queued style/resize callbacks can then call Plotly on
  that purged container. The shipped removal boundary invalidates the guard.
  It does not replace resize methods, change Plotly source, catch production
  errors, or disable a renderer during live adapter replacement.

The viewer uses Panel/Param/Plotly directly; HoloViews is not in this path. Panel
is a HoloViz project, which is distinct from the HoloViews library. Existing
private Panel promise/camera hooks remain compatibility debt. Retire each only
when an upstream native implementation passes its same two-stack histories with
that local compatibility step removed. No upstream issue/message was sent.

## Rating: 4.0/5

This is engineering judgment using the same seven equally weighted criteria,
not formal certification or a fresh review of every library function. The mean
is 28.2/7 = 4.03, rounded to **4.0/5**, up from the independent review's 3.8.

| Criterion | Stars / 5 | Assessment |
| --- | --- | --- |
| Correctness | 4.2 | Confirmed queue/cleanup cases fixed and container scope explicit; construction-time limits remain. |
| Ownership and recovery | 4.4 | Independent failures, retries, native delegation and replacement lifetimes have direct regressions. |
| Performance architecture | 4.1 | Obsolete camera intent is bounded and matched burst work/timing improve; full p95 and heap budgets remain unqualified. |
| Maintainability | 3.7 | No global/grid/resize wrappers were added, but private Panel hooks and composed lifetimes remain complex. |
| Test effectiveness | 4.6 | Red/green shipped-source tests, real multi-stack faults, strict browser guards and notebooks; selected UI coverage is not the full suite. |
| Dependency compatibility | 4.2 | Updated explicit Bokeh floor and both pinned endpoints verified; not the entire dependency Cartesian product. |
| Release confidence | 3.0 | Hosted CI and deployed platform/assistive-technology/GPU gates remain open. |

To improve the rating further, prioritize these outcomes:

1. Get hosted jobs to execute and pass without weakening gates; keep fresh
   isolated-package evidence and the full notebook/browser matrix in CI.
2. Obtain upstream parent/removal contracts and reduce private integration code.
   Expand construction-time support only with native protocols and real tests;
   otherwise keep the documented limits, rather than adding caller-class patches.
3. Add model-based whole-lifetime sequences combining queue state, parent types,
   dimensional changes and multiple faults. Preserve typed negative controls and
   the existing original-counterexample tests.
4. Measure full viewer p95 and retained CPU/browser memory under representative
   large graphs and mixed interactions, with matched hardware and retained raw
   artifacts; do not extrapolate from the three-node burst experiment.
5. Complete deployed OS/browser, spoken accessibility and physical GPU lifecycle
   qualification before raising release confidence toward a 4.5+ overall result.

Hosted pipeline for 4f0ff79:
[3222498364](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3222498364). All seven jobs fail before starting
with ci_quota_exceeded and started_at=null. No runner, billing, skip or allowed-
failure policy was changed. This is an external execution blocker, not a local
passing CI result.
