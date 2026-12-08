# Python Workflow Definition in NOMAD

This demonstration imports Python Workflow Definition (PWD) graphs into NOMAD,
groups connected helper functions into expandable stages, and links calculation
tasks to parsed calculation records. Importing a workflow does **not** execute it.

## View without installing

[Download the two-slide overview](slides/PWD_Support_in_NOMAD_Overview.pptx).
The editable deck includes paper/code citations and speaking notes.

![PWD context and NOMAD integration](slides/slide_1_preview.png)
![Quantum ESPRESSO workflow in NOMAD](slides/slide_2_preview.png)

The original PWD concept and energy–volume example are described in
[Janssen et al., arXiv:2505.20366](https://arxiv.org/abs/2505.20366).
The bundled `data_export.zip` is a **demonstration fixture with mock calculation
data**, not a new scientific result or a reproduction of the paper's results.

## Launch the demo

Prerequisites: Git, [uv](https://docs.astral.sh/uv/) **0.11.28 or newer**,
and a running Docker engine with Docker Compose v2 supporting `--wait`.
Allow at least 8 GB RAM for Docker. Python 3.12 is selected by `.python-version`;
uv can download it. Initial dependency downloads and Keycloak startup can take a
few minutes, especially on Apple Silicon (the test Keycloak image uses amd64).
The checked setup uses macOS/Colima; Linux and Windows have not been verified.

```bash
git clone --branch demo/python-workflow-definition --recurse-submodules \
  https://github.com/JFRudzinski/nomad-distro-dev.git nomad-distro-dev-pwd-demo
cd nomad-distro-dev-pwd-demo
uv sync --frozen
uv run --frozen poe setup
uv run --frozen poe start
```

Keep the last command running, then open
**<http://localhost:18000/nomad-oasis/gui/v2/>**.
Log in with the local test account: username **`test`**, password **`password`**.
This is a local development configuration with public test credentials.

`poe setup` prepares local Keycloak imports and waits for Elasticsearch, MongoDB,
Temporal, and Keycloak. `poe start` loads the tracked
[`nomad.yaml`](nomad.yaml) explicitly. Runtime data and generated imports live
under ignored `.pwd-demo/`; an existing root `nomad.yaml` is not used by this task.

## Try the workflows

Open **Projects → New Project**, enter a project name, attach an archive from
[`data/`](data) with **Add Files**, and choose **Create**. Open the project's
**Entries** tab after processing.
Every ZIP contains a named top-level directory so extracted files stay together.

| Archive | What to inspect |
| --- | --- |
| [`data_export.zip`](data/data_export.zip) | Full demo: six QE calculations, three expandable helper stages, and links to parsed calculation records. |
| [`quantum_espresso.zip`](data/quantum_espresso.zip) | Recipe only: calculation tasks and helper stages render without calculation files. |
| [`arithmetic.zip`](data/arithmetic.zip) | Three Python functions remain at the top level, with source-path metadata. |

Wait for processing, open the entry with mainfile `workflow.json`, and inspect its
**Workflow** card. For `data_export.zip`:

1. Set the task range/filter to **`0:9`** if the last stages are outside the
   default displayed range. The overview has six calculation tasks and three
   utility stages.
2. Expand a utility stage by clicking its rectangle. Connected helper functions
   should appear inside, with connections to the surrounding stages.
3. Expand a calculation task, then click its title to open its parsed QE record.
   Inspect the structure and calculation metadata.

The graph supplies `working_directory` inputs; these are part of the published
example. The parser uses the graph's execution context and NOMAD's parser
registry to identify calculation files. A directory must have exactly one
parser-matched entry-producing file before its task becomes a reference. There
is no special `.out` rule. Function nodes retain their inferred module paths and
also link uploaded source files, with descriptions and identified line ranges when available. External
library functions retain metadata when their sources were not uploaded.

The workflow also exposes three specification inputs: **PWD graph specification**,
**PWD Python implementation**, and **PWD software environment**. Click an input's
circle, then its label, and follow **File** to preview it. The conda file declares
requirements; it is not installed or treated as an observed runtime environment.
The restored QE source/environment files and their origin are documented in the
ZIP's `README_PWD_FIXTURE.md`.

For a repeatable API check, leave NOMAD running and use another terminal:

```bash
uv run --frozen poe demo-check
```

This logs in as `test`, creates a fixture upload, verifies the three connected
helper groups, and opens all six calculation archives through the API. It prints
the workflow entry URL for the visual check. Each run creates an upload; to
recheck one, use `uv run --frozen poe demo-check --upload-id <id>`.

For the complete example and nested-directory regression check, including
reprocessing the uploads:

```bash
.venv/bin/python dev_notes/python_workflow_definition_demo/check_full_demo.py
```

This creates four local test projects. The nested fixture contains two separate
`run_1` directories and a misleading flat directory. Generated fixtures and
results stay under ignored `.pwd-demo/specification-test/`. Use
`--reprocess-existing` to check the same projects again. The [test report](full_test_20261208.md) records
the API and GUI checks for the earlier directory fix. The
[current feature report](specification_files_implementation_20261208.md) records
all three file links, source ranges, and the NOMAD 2.0 compatibility checks.

## Reproducible source versions

The distro's Git links and committed `uv.lock` are authoritative. Use
`git submodule update --init --recursive` to restore them; avoid
`git submodule update --remote` for this demo.

| Package | Tested revision |
| --- | --- |
| NOMAD | `9b101b103951` |
| NOMAD GUI | `8e3688eaa2a5` |
| PWD parser | `fbde9927da86` ([PR #20](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/pull/20), pre-merge candidate) |
| Electronic parsers | `95207c87b75b` |
| Atomistic parsers | `c782e592159e` |
| Run schema | `4bc2282fdd59` |
| PWD library, FAIRmat fork | `ec58aedf5f28` |

Some historical source branches were deleted after merging. The immutable pins
remain publicly fetchable; `.gitmodules` names maintained branches as update
hints. A leading space in `git submodule status` confirms a matching pin.

The PWD fork is synchronized with upstream `782908a2022d` and retains optional
function-node `output` and `working_directory` metadata. The
[upstream proposal branch](https://github.com/FAIRmat-NFDI/python-workflow-definition/tree/feature/function-execution-metadata)
documents that small extension. Connected utility grouping, function provenance,
and NOMAD calculation references live in the parser; the original integration
was merged in [PR #17](https://github.com/FAIRmat-NFDI/nomad-parser-python-workflow-definition/pull/17).

To update an existing clean demo clone:

```bash
git fetch origin
git switch demo/python-workflow-definition
git pull --ff-only
git submodule sync --recursive
git submodule update --init --recursive
uv sync --frozen
```

## Stop and troubleshoot

Stop `poe start` with **Ctrl-C**, then run `docker compose down` from the demo
root. MongoDB and Elasticsearch volumes and `.pwd-demo/` are retained for the
next run. Temporal's development server resets its execution history on restart;
let uploads finish processing before stopping. Do not pass `-v` unless you
intend to delete the demo databases.

The Compose project is `nomad-pwd-demo` and uses no fixed container names. Its
loopback-only host ports are **18000** (NOMAD), **18008** (Keycloak), **19200**
(Elasticsearch), **27018** (MongoDB), **17233** (Temporal), and **18080** (Temporal
UI). It can coexist with the usual NOMAD ports. Run one copy of this demo stack
at a time; stop its earlier process before starting another copy.

If infrastructure startup times out, inspect `docker compose ps` and
`docker compose logs --tail 50 keycloak`, then rerun `uv run --frozen poe setup`
when services are healthy. If Docker cannot be reached, start Docker Desktop or
your Colima VM first.

After parser changes, restart NOMAD and reprocess/re-upload the example; browser
refresh alone does not rebuild stored archives. After a schema change, also
hard-refresh the GUI (Cmd-Shift-R on macOS, Ctrl-Shift-R on Linux/Windows) to
refresh its cached metainfo snapshot. A stale snapshot can show empty section
cards even when the new archive data is present. For parser checks:

```bash
uv run --frozen pytest -q packages/nomad-parser-python-workflow-definition/tests
```
