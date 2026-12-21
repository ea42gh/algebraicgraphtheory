# R139–R140 verification and assessment

Implements the [ordered plan](viewer-r139-r140-plan.md) from independent review
`2d45022`. Production viewer code, dependency bounds and workflow gates remain
unchanged. GitLab is canonical; GitHub is its native push mirror.

## R139: full native camera stability

The original R136 witness now compares all three native vectors and projection
after an independent caller/server event. Three additional native witnesses
cover two nested receipts during payload, promise and scheduled inspection.
Newest eye/center/projection/revision overlap wins; the older disjoint center
field survives. Assertions verify normalized up-vector geometry and compare
full camera plus scene revision after the independent round trip. Absolute
coordinate tolerance is 1e-6, with no relative tolerance.

Seven assertion-sensitivity cases cover a healthy control and drift in eye,
two center coordinates, up, projection and revision. Substituting the original
partial eye.x predicate misses five drift cases while both controls pass; the
new assertion rejects all six drifts. This demonstrates the coverage defect,
not a new failure of the corrected production runtime. R139 adds a cleared
companion with multi-field kernel publication, live controls and 2D/3D cleanup.
Kernel publication and native-rendering evidence remain explicitly distinct.

Both pinned endpoints pass 109 configuration/course integration tests and all
63 notebook/template source checks. The companion, lifecycle and signal
notebooks execute on both endpoints. All 38 targeted native cases pass on each
engine/endpoint: 152 successful executions across Chromium/WebKit and both stacks.
Strict frontend/backend errors and acknowledged zero-connection shutdown remain
enforced. The shipped browser inventory is now 886 cases; the unchanged
JavaScript suites pass all 934 cases.

## R140: contributor status

Pending the ordered R139 checkpoint. The second step replaces the stale handoff
with stable project instructions and a shared status pointer, preserving dated
historical notes separately. No production redesign is needed.

## Hosted follow-up

Exact runtime `7b6ec9269d0eef256b23e6906f3287516c5a4530` is checked by
[50846295254](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50846295254).
Both compatibility jobs pass, each with 2,520 Python tests, all notebook execution
and editable/isolated-wheel smoke. The JavaScript job passes all 934 cases.
Four full browser jobs were still running at task entry. The new branch preserves
that source-qualified run; final conclusions are recorded separately from local
and intermediate-source acceptance.

## Remaining release gates and rating

The independent baseline is 4.6/5 under seven equally weighted criteria. These
coverage/documentation corrections improve test effectiveness and maintenance
handoff. They do not establish new latency, memory, platform, spoken assistive
technology or physical GPU results, nor remove private framework coupling.
The author's license and release decisions remain open. Final counts, hosted
status and the criterion assessment follow the completed ordered checkpoints.
