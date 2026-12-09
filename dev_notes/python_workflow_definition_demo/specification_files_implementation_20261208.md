# Specification-file links: implementation and validation

Implemented on 8 December 2026 in parser branch
`feature/pwd-specification-file-links`, commit `fbde9927da867d5e3f03165f58143723bd369a74`,
based on merged PR #19 (`eda5763`).

[Draft PR #20](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/pull/20).
The implementation plan remains in this distro note folder. No `dev_notes/`
folder was added to the parser repository.

## Delivered behavior

- Graph JSON, Python implementation, and declared conda environment have annotated
  file sections and workflow-level specification inputs. Original PWD function
  arguments, shared graph-edge sections, utility groups, and calculation targets
  are preserved. Added context inputs are excluded from graph-node statistics.
- Function-source sections reuse NOMAD's `AnnotatedFile`: concrete uploaded file
  links, docstrings/factual labels, module/function identity, and identified line
  ranges. Existing inferred `source_path` remains available for absent sources.
- Source inspection reads files inside the workflow folder and runs static AST
  parsing in an isolated helper process. Per-file/total/count limits, CPU/memory
  limits where supported, and a parent timeout protect optional enrichment.
  Uploaded Python and conda declarations are never executed or installed.
- Both environment suffixes are accepted. Identical aliases deduplicate;
  conflicting aliases stay explicitly linked without a unique-environment claim.
- The QE export's empty source/environment placeholders were restored using the
  corresponding historical upstream example. The fixture README records origin,
  hashes, formatting adaptation, and the upstream BSD license. Calculation records
  remain mock demonstration data; restoration does not establish execution provenance.
- The parser and demo now declare NOMAD **2.0 or newer**. The PWD library pin and
  the demo's NOMAD/GUI/calculation-plugin pins are unchanged.

The viewer opens complete source files. Line jumps/highlights remain a separate
GUI follow-up; no unsupported line anchors were added to file paths.

## Automated validation

**117 tests passed** in each environment (45 new regression cases):

| Environment | NOMAD | Validation |
| --- | --- | --- |
| Isolated Python 3.12 environment | Published `nomad-lab==2.0.0` | Full parser/schema suite |
| Demo Python 3.12 environment | Editable `2.0.1.dev27+g9b101b103` | Full parser/schema suite and integrated uploads |

Verified imports point to the intended parser checkout. The minimum-version test
uses the published NOMAD wheel, not the distro's workspace override. Ruff lint,
changed-file formatting, and the strict MkDocs build pass. GitHub CI
[install-and-test and Ruff](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/actions/runs/48177362819)
also passed for the pushed commit. Documentation uses the
existing isolated environment compatible with the pinned Material theme.

Fresh uploads and subsequent reprocessing passed for every example below, with
zero failed entries and stable file hashes, source locations, graph structure,
and calculation targets.

| Example | Entries | Tasks | Helper group sizes | Linked source nodes | Calculation links |
| --- | ---: | ---: | --- | ---: | ---: |
| Arithmetic | 1 | 3 | None | 3 | 0 |
| QE recipe | 1 | 9 | 2, 6, 3 | 9 | 0 |
| Restored QE export | 7 | 9 | 2, 6, 3 | 9 | 6 |
| Nested QE regression | 8 | 9 | 2, 6, 3 | 9 | 6 |

Every example has three specification-file links; their raw contents were
retrieved through the API. Function line ranges were checked against the uploaded
source. The remaining eight QE function nodes belong to the unbundled PWD shared
library and correctly retain inferred metadata only. The nested fixture still
selects distinct `branch_a/run_1` and `branch_b/run_1` records and excludes a valid
flat decoy. The eighth entry is that independently parsed decoy.

Repeat with:

```bash
.venv/bin/python dev_notes/python_workflow_definition_demo/check_full_demo.py
```

Generated nested ZIPs and run-specific results are ignored under
`.pwd-demo/specification-test/`. Each fresh run creates four local test projects;
use `--reprocess-existing` to reuse the current results.

## Observed GUI behavior

- The QE graph renders its three specification inputs. Clicking the environment
  circle and then its label opens its annotated section. **File** opens readable
  conda YAML, including `qe=7.2`, in a preview drawer.
- The arithmetic `get_sum` task opens its `PythonFunctionSource` section, showing
  module `workflow`, source `workflow.py`, a factual description, and lines 5–6.
  Its **File** link opens the uploaded Python source in the preview drawer.
- The QE graph shows all nine tasks with filter `0:9`; utility stage #1 expands
  to two connected functions. Expanding a calculation and following its title
  opens the QE record for `data_export/mock_calculation_5/scf.out`.
- A stale browser metainfo snapshot initially showed an empty annotated-file
  card. A hard refresh loaded the correct schema; no product workaround was
  needed. The launch guide now documents this after parser/schema updates.

Uploads were submitted through the API. Native GUI file selection was not
retested for this parser-only change. The demo remains running at
<http://localhost:18000/nomad-oasis/gui/v2/> with the documented local test account.

## Local entry links

These IDs are specific to this running demo and do not transfer to a fresh clone.

- [arithmetic](http://localhost:18000/nomad-oasis/gui/v2/projects/XLatijLXSfipcP73xrRSuQ/entries/Zcb2V9lAukcviZneqj2CTVAvXtw1)
- [quantum_espresso](http://localhost:18000/nomad-oasis/gui/v2/projects/iLF2X3bNTqmR0Kqk5ZIj-A/entries/_t4eLQAP-drSeicxzfOlAF3Mugph)
- [data_export](http://localhost:18000/nomad-oasis/gui/v2/projects/wZtCPsT7Rai1wi6nz4PoRg/entries/tGNhaug-sFmUrX1KL29iFvYaEO9E)
- [data_export_nested](http://localhost:18000/nomad-oasis/gui/v2/projects/D7QBB3SyRPi0Nv9IQjXxSw/entries/_EdHhkrsnpU-0v_4fdwc9QW_He6o)

## Preliminary review follow-up — 9 December 2026

Parser commit `29fbe50` tightens the cumulative read/attempt limits, adds 12
regressions, simplifies the companion-file docstring, and clarifies the source
inspection guarantees. Both environments now pass **129 tests**. See the
[review report and prepared replies](pr20_preliminary_review_followup_20261209.md)
for the final validation and thread dispositions.
