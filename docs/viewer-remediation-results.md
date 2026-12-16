# Viewer remediation: release evidence

Date: 2026-12-16. Read alongside the [ordered plan](viewer-remediation-plan.md)
and historical [release audit](viewer-release-audit.md). Results describe observed
workloads and environments, not universal guarantees or a production release.

## Correctness and compatibility

The four reviewed defects are addressed with history, arithmetic, ownership and
error-identity regressions. Independent verification also exposed late camera
snapshots and a minimum-stack initial-turntable interaction failure. The camera
protocol distinguishes passive adoption from explicit commands, publishes settled
interaction state for SAVE, and uses explicit orbit mode for initial 3D scenes.
Both stacks pass the affected first-drag/style/keyboard/SAVE/RESTORE workflow.
The test observes settled canvas geometry before the gesture and retains strict
camera comparisons; it does not substitute a scripted camera change for dragging.

Pre-maintenance evidence: both pinned Linux endpoints passed 1,364 Python tests
and all 30 notebook executions. Current passed 57 browser cases and source/wheel
checks. Minimum's first full browser run was 56 passed/1 failed; after the orbit
fix both targeted camera cases pass, and minimum source/wheel checks pass. This
initial failure is retained in the logs. Final complete reruns are recorded below.
Six further regressions cover native process observation, orbit initialization
and extreme edge scale carriers. The combined color/benchmark suite passes 94
cases. All generated reports and executed notebook outputs remain in `build/`.

## Timing observations

Candidate revision label: `327267b+step5`; this is the parent plus the step-5
working changes committed with this report. The later hidden scale-carrier fix
is outside the timing workload (`edge_showscale=False`). Use the committed
benchmark CLI and seeded workload, rather than treating these numbers as fixed
thresholds. No heavy verification work overlapped timing collection; memory
collection ran separately afterward.

Workload: 1,000 nodes, 2,000 edges, eight exact edge styles, numeric node colors,
seed 42, random layout, labels/arrows off, Dense approximation off.

| Observation | 2D p50 / p95 (ms) | 3D p50 / p95 (ms) |
| --- | ---: | ---: |
| Python GUI update and Bokeh model patch, Windows ARM64 Python 3.14.2, 21 warm samples | 27.97 / 42.06 | 31.75 / 40.94 |
| Browser edit round trip, 30 measured samples | 116.25 / 152.97 | 171.05 / 246.55 |
| Browser Plotly update window | 45.45 / 67.73 | 19.35 / 33.23 |

Browser environment: Linux ARM64/WSL2, Python 3.15.3, pinned current dependencies,
headless Chromium 160.0.8195.19, Panel-bundled Plotly.js 3.1.0, 1280x900,
pixel ratio 1, SwiftShader software WebGL. This differs from the earlier native
Adreno/visible-Chrome measurements, so no speedup/regression is inferred from
cross-environment comparisons. The 3D p95 frame gap was 100 ms: native frame and
scheduling costs remain material beyond Python rendering. The 100 ms end-to-end
p95 target remains unmet; the documented teaching-workload exception remains.

## Memory observations

Python: 20 lifecycle cycles per dimension, 100 nodes/eight styles, 32 edits per
cycle, two excluded warm cycles, separate tracemalloc/GC pass. Both dimensions
kept nine traces, 194 models, 492 watchers and two session callbacks while live;
counts before/after edits matched in every cycle. Every tracked owned object was
collected after close and harness-owned Document detachment. Post-GC traced
retained deltas were 206.24 KiB (2D) and 300.91 KiB (3D); process RSS grew 8.44 MiB
and 7.84 MiB. Object collection is not proof of allocator/process-memory release.

Browser: five measured lifecycle cycles per dimension at 1,000 nodes, plus two
excluded warm cycles; forced renderer GC occurs only in this separate pass.
Each close detached instrumentation and left zero visible canvases. Post-close
JS heap stayed approximately 20.81–20.88 MiB (2D) and 21.05–21.06 MiB (3D).
Three-dimensional DOM observations stayed at 878 nodes/204 listeners; 2D had one
transient 1,088/266 observation and returned to 878/204. No indefinite-run bound
is inferred from five cycles.

New CDP-scoped native process observations:

| Post-close process RSS | 2D range (MiB) | 3D range (MiB) |
| --- | ---: | ---: |
| Renderer processes | 254.27–256.74 | 254.08–263.88 |
| GPU process | 202.92–209.68 | 207.14–210.35 |

RSS includes process pools, caches and shared pages. GPU-process RSS measures
CPU residency of that process, including SwiftShader, and is **not GPU VRAM or
allocation bytes**. GPU allocation remains `null`. Missing/exited process data
also remains unknown, never a false zero. Dedicated native-driver profiling and
longer target-hardware runs remain necessary for stronger reclamation claims.

## Hosted and platform gates

[Pipeline 3210134853](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210134853),
for pushed `327267b`, failed all five jobs before runner startup with
`ci_quota_exceeded`. This was checked through the public GitLab API during this
step. Restoring quota or providing an eligible runner is external action;
local runs do not establish hosted CI success. No billing or runner setting was
changed, and no job was skipped or marked optional.

The supported-version Cartesian product, macOS, additional architectures,
physical GPU drivers, other browser engines and real screen readers are not
established by these endpoint runs. Retain the overall release rating at 3/5
until the relevant gates have evidence. A numbered plan's completion does not
close an unavailable external gate.


## Final maintenance verification

| Environment | Python tests | Executed notebooks | Real browser cases | Packaging |
| --- | ---: | ---: | ---: | --- |
| Windows ARM64 Python 3.14.2 | 1,372 passed | Course-kernel execution separately below | Live notebook check | Installed project imports |
| Pinned minimum Linux Python 3.11.18 | 1,372 passed | 30 passed | 57 passed | Source/wheel and isolated core imports/models/assets/cleanup passed |
| Pinned current Linux Python 3.15.3 | 1,372 passed | 30 passed | 57 passed | Source/wheel and isolated core imports/models/assets/cleanup passed |

All 36 shipped JavaScript cases pass. The original minimum-stack initial-drag
failure is fixed; the final full browser run passes, including exact camera
retention and keyboard SAVE/RESTORE. No assertion was weakened or skipped.

The two mounted compatibility regressions initially failed on the name-based
construction. Shared label capability selection and displayed-widget access now
preserve all widget/model identities across dimension and settings updates.
The representative GUI test's warning count decreased from 36 to five, without
blanket filters. Remaining button_type/color deprecations, the large GUI and
scoped private framework adapters remain future maintenance work within the
published dependency bounds.

Live JupyterLab verification also restarted and executed all six notebook code
cells in the project's course kernel. Signal toggles restore base/numeric/bar
presentation; extreme values render black/gray/white; Opacity's error state and
description associate correctly and clear after a valid edit. Camera radius
keyboard edits and SAVE/RESTORE work. The writable container notebook remains
available for inspection; committed notebook sources have cleared outputs.

These checks establish the tested environments and routes. They do not close
the hosted quota, physical GPU, latency, cross-engine or screen-reader gates.


Final implementation commit `51e219a` is pushed. Its
[pipeline 3210387285](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210387285)
failed all five jobs before runner startup with `ci_quota_exceeded`; each job's
`started_at` is null. No hosted tests or artifacts were produced. This final
status was verified after pushing the code, independently of local results.
