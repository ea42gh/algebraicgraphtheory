# Falsy primary cleanup plan

1. Replace truthiness with an explicit hasPrimary flag in the test helper and its catch boundary. Preserve every thrown value, including null and undefined; no runtime or dependency changes.
2. Add fast scalar regressions for Error, zero, false, empty string, null, undefined and NaN with secondary cleanup failures. Extend the existing native regression with one zero-valued primary, keeping Error and no-primary cases.
3. Execute affected native observation/cleanup cases and the existing cleared companion on both stacks, audit provenance and source parity, document results and publish. Check the preceding hosted run separately. If still running at publication, the requested push may supersede it under branch concurrency; record that rather than claiming completion or waiting indefinitely for redundant old-source qualification.
