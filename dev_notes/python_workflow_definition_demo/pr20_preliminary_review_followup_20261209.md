# PR #20 preliminary review follow-up — 9 December 2026

Parser branch: `feature/pwd-specification-file-links`.
Fix: [29fbe50](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/commit/29fbe50).
The following replies are prepared for posting. No replies have been posted and
no review threads have been resolved by this follow-up.

## 1. YAML wording

[Review thread](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/pull/20#discussion_r4853550013)

Proposed reply:

> Simplified the docstring to “Python module and conda environment companion
> files” in 29fbe50. Support for both YAML suffixes remains in the companion-file
> resolver and is documented where the concrete filenames matter.

Disposition: addressed; ready to resolve after posting/acknowledgment.

## 2. Cumulative source-read budget

[Daniel's review thread](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/pull/20#discussion_r4861208504)

Proposed reply:

> You're right: the previous total counted only files accepted for AST
> inspection. Fixed in 29fbe50. `MAX_TOTAL_SOURCE_BYTES` now bounds cumulative
> source reads, including rejected files and the extra byte used to detect an
> oversized file. Each read is capped by the remaining budget, and
> `MAX_SOURCE_FILES` limits attempted files before opening them, including empty,
> oversized, and unreadable candidates. Failed reads retain their reserved byte
> allowance so a partial read followed by an I/O error cannot bypass the limit.
>
> A file that fills the remaining read budget is conservatively skipped because
> EOF cannot be established; we never inspect a potentially truncated prefix.
> Earlier complete files can still be inspected. Added 12 regressions covering
> rejected-file accounting, attempt limits, zero budgets, exact boundaries,
> preserved valid sources, and partial read errors. All 129 tests pass against
> both published NOMAD 2.0.0 and the pinned demo checkout. The constants and
> tutorial now document these semantics explicitly.

Disposition: implementation addressed; leave open for Daniel to confirm the fix.

## 3. Source inspection and execution safety

[Safety discussion](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/pull/20#discussion_r4853592450)

Proposed reply:

> Thanks for checking. Uploaded Python is read as source bytes and passed to
> `ast.parse()`; it is never imported, evaluated, or executed. Function bodies,
> module-level statements, imports, and decorators in that source do not run.
> Source candidates must resolve inside the workflow folder, which is stricter
> than the project/upload boundary; tests cover escaping symlinks and invalid
> module paths. Existing source fixtures contain a top-level `raise` to detect
> accidental execution.
>
> The trusted inspector runs in a separate Python process with `-I -S` and a
> five-second parent timeout; CPU/memory limits are applied where supported.
> Python isolated mode is not an OS security sandbox, and the timeout covers
> the AST helper rather than filesystem reads. The documentation now makes
> these distinctions explicit. The cumulative source-read issue raised in the
> separate thread is addressed in 29fbe50.

Disposition: clarification prepared; retain the reviewer's opportunity to confirm.

## Validation

- Full parser/schema suite: **129 passed** in the demo's Python 3.12 environment
  with editable NOMAD `2.0.1.dev27+g9b101b103`.
- Full suite: **129 passed** with published `nomad-lab==2.0.0` in the isolated
  compatibility environment.
- Ruff lint and changed-file formatting pass.
- Strict MkDocs build passes in the compatible isolated documentation environment.
- [GitHub Actions run 48387730070](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/actions/runs/48387730070):
  both `ruff-linting` and `install-and-test` passed for `29fbe50`.
- Integrated API reprocessing passed for all four existing uploads: arithmetic,
  QE recipe, QE data export, and the nested-directory/decoy variant. Workflow
  identity, entry/task counts, connected utility groups, calculation references,
  raw specification-file hashes, and function file/line metadata match the saved
  baseline. Arithmetic retains three top-level tasks; each QE variant retains
  nine top-level tasks and utility group sizes `[2, 6, 3]`. Both export variants
  retain all six calculation links.
- This follow-up validates the reprocessed archives through the API. GUI checks
  from the original feature implementation are recorded in the implementation
  report; they were not repeated for this source-budget-only change.

The initial integrated run passed the first three fixtures, then timed out on
nested processing while Temporal logged internal database `interrupted (9)`
errors. Restarting Temporal and the backend restored namespace access. The
interrupted upload retained an orphaned workflow ID: the legacy CLI reset did
not clear it, so `Upload.stop_processing()` was used for this test upload before
reprocessing it. The nested retry passed all baseline comparisons. No upload
files or data volumes were removed. The backend remains available on port 18000.
Runtime logs are local under `.pwd-demo/specification-test/`:
`review_reprocess_20261209.log`, `review_nested_20261209.log`, and
`review_backend_20261209.log`.

No schema fields, fixture contents, or dependency pins changed in this follow-up.
The demo parser Git link is updated to `29fbe50`.
