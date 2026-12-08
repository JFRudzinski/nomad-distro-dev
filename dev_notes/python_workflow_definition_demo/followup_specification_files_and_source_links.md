# Follow-up PR: PWD specification files and function source links

Status: implemented on `feature/pwd-specification-file-links` at `fbde9927da86`,
based on merged PR #19 (`eda5763`), with NOMAD 2.0+ as the supported baseline.
Draft [PR #20](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/pull/20)
and the [implementation report](specification_files_implementation_20261208.md)
record the delivered behavior and checks.
This work follows PR #19 and does not change that PR. Keep this plan in the
`demo/python-workflow-definition` distro branch, outside the parser repository.

Proposed parser PR title: **Link PWD specification files and Python function sources**.
Create its feature branch from the parser's main branch after PR #19 merges.

## Intended behavior

A workflow imported into NOMAD should expose all three parts of its PWD
specification: the JSON graph, the Python implementation, and the declared conda
environment. Users should be able to open the uploaded files. A Python function
node should additionally show its module, function name, source file, available
docstring, and an identified line range.

The conda environment is a workflow-level specification input. It describes
requirements; it does not establish which packages were installed during an
execution. Importing the files neither installs dependencies nor executes code.

## Investigation and evidence

The checked distro is `demo/python-workflow-definition` at `4a3aa91`, with parser
`fix/15-nested-working-directories` at `13877d7`. Its NOMAD/GUI revisions are
`9b101b103951` / `8e3688eaa2a5`; the installed PWD library is the FAIRmat fork
`ec58aedf5f28`. Upstream PWD was fetched and inspected without switching the
local feature branch. Its main branch is `782908a2022de8d480550d96a4169b0f10cf8fae`.

### Original QE files are available

Upstream PWD contains the QE implementation and conda declaration. Use the
historical pair at `9c60a2f6089b553072a31489a205830c4bcf4209` for the demo restoration:

- [Original QE workflow.py](https://github.com/pythonworkflow/python-workflow-definition/blob/9c60a2f6089b553072a31489a205830c4bcf4209/example_workflows/quantum_espresso/workflow.py)
- [Original QE environment.yml](https://github.com/pythonworkflow/python-workflow-definition/blob/9c60a2f6089b553072a31489a205830c4bcf4209/example_workflows/quantum_espresso/environment.yml)

Checks actually performed:

- The original Python file is 2,672 bytes. Its SHA-256 is
  `8f1e9f69001ef067d035ab80e4c75ba9db8d53aeb9d3108d1ffc0f0a14019035`.
- Its eight top-level function definitions match the existing parser QE recipe
  fixture when compared as ASTs without location attributes. The full module
  AST differs because the local fixture sorts imports; textual formatting also
  differs. This is a definition comparison, not an execution/reproducibility test.
- The historical environment is byte-identical to the recipe fixture's
  `environment.yaml`: 131 bytes, SHA-256
  `e056d67994cad21c6e9eb77f6900d9a5c4845f8948369e6d3bab081e399e1205`.
  It declares QE 7.2, ASE 3.24.0, matplotlib 3.10.1, xmlschema 3.4.3,
  optimade 1.2.3, and qe-tools 2.0.0.
- Current upstream main declares QE 7.5 and newer dependencies. Its source file
  has the same byte hash, but its environment should not silently replace the
  historical QE 7.2 declaration.
- Both `tests/data/data_export/workflow.py` and `environment.yaml` are zero-byte
  files. They were introduced that way in parser commit `5d0b4c1448ff`, PR #7.
  They therefore appear to be companion-file placeholders; no intent was inferred
  beyond their recorded contents/history.
- The same empty files occur inside both
  `tests/data/data_export/test_upload.zip` and the distro's
  `dev_notes/python_workflow_definition_demo/data/data_export.zip`.
- All four `workflow.*` functions referenced by the data-export graph exist in
  the original source. `python_workflow_definition.shared.get_dict/get_list`
  belong to the library; their source files are not included in that bundle.

The [PWD paper](https://arxiv.org/abs/2505.20366) and
[upstream format description](https://github.com/pythonworkflow/python-workflow-definition#format)
identify the environment, Python module, and graph as the three specification
components. The restored source is the corresponding published example
implementation, not proof that the mock calculation records were produced by it.

### Current parser and NOMAD support

- `PythonFunctionSource` currently contains `module`, `function_name`, and an
  inferred `source_path`. Tasks already reference these sections through
  `task.section`; retain those section paths and references.
- Companion checking requires `workflow.py` and exactly `environment.yaml`.
  It checks existence, including accepting empty files, and does not archive a
  link to either. Upstream calls the environment `environment.yml`.
- `WorkflowExecutionEnvironment` exists but is not populated by this parser.
  Its runtime-oriented fields must not be filled with inferred execution claims.
- NOMAD's `AnnotatedFile` provides `file` and `description`, with raw-file and
  file-editor annotations. `ElnFileManager` is the larger ELN entry containing
  repeated `AnnotatedFile` sections. A whole new ELN entry per function is not
  needed. See [the built-in schemas](https://docs.nomad-lab.eu/develop/reference/built_in_eln_schemas.html#elnfilemanager).
- The current `Link.section` can reference an archive section containing an
  annotated raw-file path. The pinned GUI draws workflow inputs connected to the
  containing workflow even when they are not arguments of an individual task.
- The pinned GUI's `TextFileViewer`/`TextViewer` renders plain text and does not
  implement line-anchor navigation. A file link and stored line numbers can be
  delivered in the parser PR; jumping/highlighting requires a separate GUI PR.
- Compatibility finding: the parser declares `nomad-lab>=1.3.0`. Local NOMAD
  release-tag inspection found neither `AnnotatedFile` nor `ElnFileManager` in
  v1.3.0 through v1.3.16, and both in v1.3.17. Do not introduce the import while
  leaving an incompatible declared minimum.

## Proposed design

### 1. Represent the specification files explicitly

Add a repeated `specification_files` subsection under the workflow method.
Use a small `PWDSpecificationFile(AnnotatedFile)` section with a role enum:
`graph`, `python_source`, or `environment`. Store concrete file paths relative to
NOMAD's upload root, such as `data_export/environment.yaml`; never server paths.
Give each file a concise description identifying its specification role.

Create workflow-level `Link` inputs with distinct labels:

| Label | File section |
| --- | --- |
| PWD graph specification | uploaded workflow.json |
| PWD Python implementation | uploaded workflow.py |
| PWD software environment | selected uploaded environment.yaml or environment.yml |

These are NOMAD specification/context inputs, distinguishable from original PWD
argument nodes. Do not insert nodes into `pwd_nodes`, modify the original JSON,
add arguments to Python functions, or invent function-to-function data edges.

Attach these inputs after utility grouping and calculation-reference resolution.
Make attachment idempotent and reuse each method file section when processing
runs again. Preserve original graph counts in `method.original_node_count` and
`original_edge_count`; update/document checks that count the enriched NOMAD view
so specification inputs are not reported as original scientific graph nodes.

Keep the original PWD graph and its input/output section identities intact.
Calculation task counts, utility membership, and calculation targets must not
change. Check graph readability with the three additional context inputs.

### 2. Add real file support to function provenance

Prefer `PythonFunctionSource(AnnotatedFile)` so the existing function section
itself exposes the file link and description. Keep its existing definition name,
section location, `module`, `function_name`, and `source_path` for compatibility.
Add optional `line_start` and `line_end` integer quantities.

- `source_path` stays an inferred module-relative path, as today.
- Inherited `file` is set only when a corresponding uploaded file has been
  resolved, and contains its actual upload-relative path.
- Inherited `description` uses a source docstring when present; otherwise use a
  factual label such as `Python implementation of workflow.calculate_qe`.
- Line fields are set only when the function definition is identified uniquely.
  Include decorators in the displayed start range; the end is inclusive.
- Multiple functions may reference the same raw file. Do not duplicate its bytes
  or create additional `.archive.*` entries.

Compatibility decision: require `nomad-lab>=2.0.0`, as requested during
implementation. Validate the published 2.0.0 release in an isolated environment,
plus the pinned demo checkout. Reuse its built-in `AnnotatedFile` directly; no
legacy import fallback or PWD library API change is needed.

### 3. Resolve uploaded source files without importing them

Resolve module candidates relative to the folder containing `workflow.json`.
Start with deterministic module layouts: `<module path>.py` and
`<module path>/__init__.py`; `workflow` resolves to the required `workflow.py`.
Validate module identifiers and require a unique contained candidate. Do not
search the server's environment, import packages, fetch sources from the internet,
or use the execution-directory basename rebasing rule for source files.

Use NOMAD upload context/path handling and a common containment check for source
and environment files. Reject path traversal and symlinks escaping the workflow
folder. Keep concrete file links upload-relative with forward slashes. If upload
metadata/context cannot establish a valid raw-file reference, retain inferred
metadata without fabricating a link.

Read source and use `ast.parse`/`ast.get_docstring` without executing it. Locate
unique top-level `FunctionDef`/`AsyncFunctionDef` nodes matching the function name.
Cache each file's source/AST for the duration of a parse. Imported aliases,
re-exports, dynamically generated functions, ambiguous definitions, and unsupported
qualified names retain metadata/file links where known, without guessed lines.
External library functions remain metadata-only when their source is not uploaded.

Handle empty files, syntax/encoding errors, unavailable end locations, and resource
limits without losing the workflow. Apply explicit file-size and parsing-resource
budgets; use an isolated bounded helper if needed to ensure pathological AST
input cannot take down the worker. Parsing source is not a blanket guarantee of
resource safety. Never use `exec`, `eval`, module import, or an inspection method
that imports the uploaded module. [Python AST reference](https://docs.python.org/3.12/library/ast.html)

### 4. Handle the declared conda file consistently

Unify `_check_required_companion_files`, `_has_companion_files`, and
`_log_companion_files` around one companion-file resolver.

- Accept either `environment.yaml` or `environment.yml` in the workflow folder.
- With both present and byte-identical, choose `.yaml` as the canonical input
  and avoid duplicate context links. This covers the existing QE recipe fixture.
- With both present and different, retain both annotated candidate files and
  distinctly named environment inputs, warn about ambiguity, and do not claim a
  unique environment. Do not silently choose by filename priority.
- Preserve the existing failure for absent required companion files; keep JSON
  recognition separate from companion validation.
- Empty files may still be linked, but report them as empty/uninformative. Source
  enrichment failure must not make an otherwise valid graph disappear.

For this PR, the authoritative environment representation is the linked file and
its description. Parsing conda dependency structures into searchable declared
requirements can follow separately. Do not put declared dependencies into the
existing runtime fields or install the environment during parsing.

### 5. Restore and document the demo fixture

Replace the two empty data-export companion files using the pinned historical
upstream pair. Retain the source file's original bytes where practical and record
its origin, revision, hashes, any filename adaptation, and upstream license/
attribution in fixture documentation. The conda file can retain the parser's
`environment.yaml` filename with unchanged upstream content.

Rebuild `tests/data/data_export/test_upload.zip` with its existing layout and the
distro's `dev_notes/python_workflow_definition_demo/data/data_export.zip` with its
named top-level `data_export/` folder. Inventory any additional distributed copies
before updating them. Do not alter the graph or mock calculation outputs. Keep
separate minimal synthetic empty-file cases for fallback tests.

If bundling local helper modules from the QE example, preserve their upstream
revision/relative layout and test their links too. This is not permission to
bundle installed third-party libraries automatically. The complete upstream
example already has the companion `qe_xml_parser/` directory; document what is
included and avoid claiming the restored demo is a fully reproduced execution.

## Implementation sequence and ownership

1. After PR #19 merges, branch from parser main, e.g.
   `feature/pwd-specification-file-links`. Confirm the merged directory fixes.
2. Resolve the NOMAD minimum-version compatibility gate; add additive schema
   fields/sections and round-trip tests.
3. Implement safe companion/source resolution and optional AST enrichment.
4. Add the three workflow-level specification inputs after graph construction;
   cover idempotence and unchanged graph edges/grouping/references.
5. Restore fixture companions and the parser ZIP, then document file provenance,
   declared-versus-observed environment semantics, and how to open the links.
6. Run targeted checks, then the complete suite and integrated GUI validation.
7. In a separate distro commit, update the demo ZIP, parser Git pin/branch hint,
   demo checker expectations, and launch notes. Store the new test report here.
8. Prepare the parser PR with observed results. Keep line-anchor/highlight UI
   implementation for a distinct NOMAD GUI PR; this PR only stores line metadata.

The planning-only stage left PR #19 untouched. Implementation now proceeds on
the separate feature branch above; validation results will be recorded here.

## Validation and acceptance criteria

### Targeted parser/schema tests

- All three file roles serialize with concrete upload-relative paths and render
  using standard file annotations; existing archives lacking the new fields load.
- At upload root and nested workflow folders, all context links resolve to the
  actual uploaded graph, Python source, and environment files.
- Exactly one environment alias works; identical aliases deduplicate; conflicting
  aliases remain explicit and produce no false unique-environment claim.
- Missing companions preserve existing failure behavior; empty/malformed source
  preserves the graph and usable file links while omitting unverified line data.
- Python function/docstring/decorator/async locations are correct; absent,
  duplicated, imported, unsupported, or external-library definitions do not get
  guessed locations or server-library links.
- Top-level side effects in a source fixture are never executed. Traversal,
  outside symlinks, invalid encoding, excessive size/complexity, and unavailable
  raw-file metadata follow the documented fallback.
- Repeated normalization, serialization, and reprocessing add no duplicate inputs
  or file sections. Original PWD counts and shared edge-section identities remain
  stable. Arithmetic has three function tasks; QE has six calculation tasks and
  utility groups of 2, 6, and 3. The nested-directory regression still selects the
  two correct `run_1` paths and excludes its valid flat decoy.
- Restored files in both ZIPs match the documented pinned bytes/content. Do not
  require uploaded packages or QE to be installed in the parser's test environment.

Run checks with the selected distro's `.venv/bin/python`, plus a deliberately
prepared environment for the new minimum NOMAD compatibility test. Run Ruff,
changed-file formatting, the full parser/schema suite, and the strict docs build
using the existing compatible isolated documentation environment.

### Integration/API/GUI checks

Upload arithmetic, QE recipe, restored QE export, and the nested-directory fixture.
Reprocess them and dereference all file and calculation targets. In the GUI:

- The three specification inputs are visible and their sections open the correct
  raw files; the environment opens readable conda YAML, not an empty placeholder.
- A local function node opens its source section, then its Python file, and shows
  a verified line range. Missing library sources remain accurately described.
- Utility stages expand and calculation navigation still works. Added context
  inputs do not obscure the scientific graph under the viewer's default filtering.
- The complete upload selection/processing flow is exercised manually if native
  file-picker automation remains unavailable; record that outcome separately.

Acceptance does not require clickable line anchors. Before a later GUI PR, agree
on the line-range URL contract, validate coordinates, preserve upload access
controls, and handle lazy-loaded text. Do not append a nonfunctional `#L...` to
raw-file paths in this parser PR.
