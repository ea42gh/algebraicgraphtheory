# R152–R155 verification results

Implements the [ordered plan](viewer-r152-r155-plan.md) after the
[independent review](viewer-r149-r151-review.md). Work is in progress; positive
checks, intentional fault controls, inherited evidence and pending hosted runs
are recorded separately. No upstream submission is made.


## R152 — incremental late callback acquisition

Current-stack late registrations no longer release or rebuild existing root
ledgers. Only the new owned callable uses public pn.io.hold around its live
Document/Comm contexts, with weak pane lookup and exact local dispatcher identity.
Final-root cleanup unwraps only those owned functions. Minimum legacy behavior
is unchanged. There is no imported private upstream callback class or provider
retry. Existing caller dispatchers remain the same objects.

Five regressions cover before/after-effect registration errors and cancellation,
actual caller notebook push reachability, exact rollback, successful recovery and
an unavailable rewrapping provider that must never be called. The latter fails
against the old current source and passes the implementation. Both stacks pass
36 targeted callback/acquisition regressions. The full cleared companion executes
in each actual core-only kernel. Eight native cases per stack pass across both
engines/dimensions, with 16 error-free closed frontend records and two clean,
acknowledged owned server shutdowns. Height/Width ArrowRight input reaches exact
native geometry, survives a Node size edit and closes cleanly.

Initial notebook validation injected a synthetic event into an already-displayed
held minimum-stack document; the model check now precedes display, with native
mounted input established separately by browser checks. The first broader native
selection's new size cases reached correct geometry but requested a close button
absent from their page variant. The corrected test mounts the existing explicit
close-control variant; geometry assertions/gestures remain unchanged. Those
failed attempts and traces remain separate from final positive acceptance.
Evidence: ignored build/quality/r152-* and build/executed/r152-*.


## R153 — replacement dispatcher ownership

The current adapter records only actual dispatchers supplied by owned pane root
ledgers in a weak value identity index. Disconnect follows those trusted objects
and its own local callable wrappers across panes; arbitrary caller metadata and
unhashable callable observers remain unclassified. No private upstream dispatcher
class is imported. The index retains no pane/model/document/comm object strongly.
The minimum legacy path remains unchanged.

Twelve cases cover same-document shared/different Comm, direct/guarded callbacks,
no/first/second-root retirement, physical removal, repeated disconnect, and caller
survival. Six fail against the R152 source, then all pass. A separate collection
regression verifies the identity index cannot retain native contexts. Both stacks
pass 49 targeted callback/acquisition cases, the expanded full companion notebook,
and eight native size/style/close cases across both engines/dimensions. All 16
frontend records close without errors, with two clean acknowledged server logs.
Cross-document GUI mounting remains explicitly unsupported; these unit/model
checks do not certify independent rendering of a shared raw Bokeh model in every
notebook output/Comm composition. The concrete exact-disconnect boundary is
verified. The two-size-slider migration remains a separate retirement option.

The predecessor run 52321849193 for 2238567 has now completed **all twelve jobs
successfully**, including the exact-source coverage gate. Browser artifact audit
is recorded separately below when complete; this does not qualify new R152–R155
source automatically.
