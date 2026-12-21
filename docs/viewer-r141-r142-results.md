# R141–R142 verification and assessment

Implements the [ordered plan](viewer-r141-r142-plan.md) from independent review
`10c2f55`, which assessed `fb577f7` at 4.4/5. Production viewer code, dependency
bounds and CI gates remain unchanged. GitLab is canonical; GitHub is its native
push mirror. Core and browser qualification use separate environments.

## Completed follow-up

[50857235804](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50857235804)
finished for exact source `fb577f748eb9d298aa709a167956e424381f3d1a`.
JavaScript passes all 934 cases, and each of four browser jobs passes all 888
cases. Both compatibility jobs fail the same seven R139 imports, with 2,522
other tests passing per endpoint. Their later notebook/package phases did not
run. This is the default core/UI dependency regression addressed by R141.

## R141: shared assertion ownership

The comparator is now a shared pytest fixture in tests/conftest.py. Core and UI
tests receive it directly; core tests no longer execute the entire UI module
through runpy. Its only dependency is pytest. Component/projection/revision
assertions retain their absolute 1e-6 tolerance and now label the mismatched
component for field-loss diagnostics.

A subprocess regression disables plugin autoload, blocks browser-only package
imports, and runs all seven existing sensitivity cases. It fails on the old
whole-module access and passes with the shared fixture. This protects a local
environment with browser extras from silently masking another dependency leak.
The actual full core suites run separately in clean `.[dev,notebooks]` venvs,
with axe, Playwright and pytest-playwright explicitly verified absent.

The new cleared companion records its actual interpreter and optional-package
availability, verifies installed core publication and idempotent 2D/3D cleanup,
and distinguishes kernel checks from native rendering. Qualification registers
an explicit kernelspec for each core interpreter and inserts an execution-only
guard verifying its venv and absent browser packages before each affected book.
The committed source remains portable with Python kernel metadata.

Both clean core environments pass all 2,530 Python tests and pip check, with
all three optional browser packages absent and installed versions retained.
All 64 notebook/template sources validate. The companion, lifecycle and signal
notebooks execute with each environment's actual core kernel: six executions.
Separate browser-equipped environments pass 37 affected cases per engine/stack,
148 native executions across Chromium/WebKit and both stacks. The 934 shipped
JavaScript cases also pass. No failure/skip, dependency widening or gate
relaxation is used to obtain these results. The core-only venvs created for the
preceding reproduction remain isolated; no browser extra is installed in them.

## R142: observable terminal fields

Pending the ordered R141 checkpoint. The second step strengthens native
projection/up input and verifies loss sensitivity against an independent
geometric reference. No runtime queue redesign is planned.

## Remaining gates and rating

The review baseline is 4.4/5 because mandatory core CI fails. Correcting its
optional-dependency boundary and closing the native field-loss blind spot should
recover confidence toward 4.6/5. Final local results and criteria follow the
completed checkpoints. Exact-source hosted completion remains separate from
local acceptance. Representative latency/memory budgets, private-hook upkeep,
version/platform qualification, spoken AT, physical GPU and author release/
license decisions remain open.
