# Quality follow-through and independent review

Started 2026-12-16 against `5edab26`, following the
[quality priorities](viewer-interaction-quality.md). Preserve prior plans/reviews
as dated evidence, public APIs, caller-owned configuration and explicit graph
ordering. Do not select a license, change billing/runner configuration or claim
unobserved GPU/accessibility behavior.

## Ordered work

1. Reproduce duplicate native camera-slider releases, investigate supported
   interfaces, then add a small owned commit-identity adapter only if needed.
   Keep native rendering, release-only updates, global throttling policy, stale
   event rejection, remount/multiple-root isolation and idempotent disposal.
   Add Python/JS and real keyboard/pointer regressions on both pinned stacks;
   execute a new cumulative quality notebook and commit/push the verified step.
2. Remove duplicate settings-to-widget writes after shared decoding; project
   committed canonical styles through the existing owner. Preserve non-style
   GUI settings/migration and single publication. Remove inert private bridge
   machinery and localize state-changing transport failure policy. Add failure,
   observer, partial-load, custom/mixed-style and cleanup tests; verify notebook /
   browser behavior, then commit/push.
3. Run matched 3D-first browser profiles on available target hardware with a
   visible foreground window; choose a measured optimization, retain exact
   fallback and repeat under matched conditions. Separate timing and memory
   passes. Exercise an additional engine and available real screen-reader/GPU
   checks without inferring results from DOM/heap observations. Record unavailable
   tooling or external gates explicitly. Commit/push implementation and evidence.
4. Check the actual hosted pipeline and run complete local endpoint, packaging,
   notebook and browser checks. Do not weaken CI to bypass infrastructure quota.
5. Independently review the resulting code and changes against all remediation
   contracts, checking for hacks, regressions, ownership and performance costs.
   Reproduce suspected issues; document remaining findings and a prioritized
   corrective plan. Reassess stars from evidence, with release limits intact.

Raw probes/reports stay ignored under `build/quality/`. Notebook sources are
cleared and portable. Each completed implementation block receives its own
regression/notebook/browser verification and commit/push; final audit records
both successful and blocked checks. Scope changes discovered during profiling
are documented rather than disguised as an unrelated rewrite.

## Results

Results follow as each block completes.


### Block 1 — native slider commit identity

The repeat-target RESTORE browser regression failed on the baseline with host
throttling both off/on. Panel documents `value_throttled` as release-updated;
Bokeh's public `ValueSubmit` is text-input-only. The existing native noUiSlider
has a documented user `change` event distinct from programmatic `set`, with
namespaced event ownership. The adapter binds that interface, preserving native
widgets, IDs, rendering and global configuration. It never writes read-only
release properties, replaces widget methods or adds an overlay control.

Each mount owns its initializer, synchronized sequence, source IDs, handlers and
observer; cleanup unsubscribes only its namespace and releases detached roots.
An external presentation epoch rejects obsolete gestures while slider commands
retain their own rapid release stream. Python edits remain supported, and the
canonical numeric widget value is synchronized even with host throttling enabled.
Thirty-six selected Python ownership/replay/close cases and seven new shipped
JavaScript protocol/disposal cases pass. Both pinned endpoints pass nine real
keyboard/pointer/rapid/repeat/remount workflows and execute the new quality
notebook. Ordinary camera/SAVE and unrelated native handlers remain covered.
Final complete queues and package smoke follow the remaining blocks.

Sources: [Panel slider](https://panel.holoviz.org/reference/widgets/FloatSlider.html),
[Bokeh ValueSubmit](https://docs.bokeh.org/en/3.5.2/_modules/bokeh/events.html),
[native noUiSlider event contract](https://refreshless.com/nouislider/events-callbacks/).


Panel preflight flags three existing browser-fixture helpers for multiple
`gui.vis` assignments. They edit renderer inputs, then call the existing atomic
GUI owner, rather than issuing independent widget/pane redraws. Exact publication
regressions cover these routes; no global throttling or extra render owner was
introduced to satisfy a syntax-only lint. The Windows root browser extra was
installed with existing dependencies constrained for native target-browser work;
core dependency ranges/pins were not changed.
