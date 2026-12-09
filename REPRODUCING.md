# Modern simulation snapshot

This branch pins the simulation workspace tested with Cecilia’s public FHI-aims HSE06 DOS calculation on 2026-12-09. Use Python 3.12, uv, Node 24 with npm 11 or later, and Docker Compose.

```sh
python3 bootstrap.py
uv sync --locked
uv run --locked poe setup
uv run --locked poe start
```

The GUI is served at http://localhost:8000/nomad-oasis/gui/v2/. The local test realm accepts the shared test account documented by Area C.

The new parser populates archive.data and workflow2. The standalone nomad-results-normalizer populates supported archive.results summaries. DOS remains in archive.data.outputs and its plot support depends on the GUI.

The bootstrap command imports two local committed core and GUI revisions from the source-bundles folder, using upstream v2.0.0 as their prerequisite. Other package commits come from the submodule URLs. Both bundle files are required when sharing this branch.

Setup builds GUI assets from the pinned source with npm ci. It creates project-specific infrastructure containers and volumes. Development ports are 8000, 9200, 27017, 7233, and 8080. Run the Oasis reproduction sequentially and use docker compose stop before switching setups.

The original checkout contains an uncommitted GUI API change. This snapshot uses the committed GUI revision. The pinned GUI dependency audit reports existing vulnerabilities. See the investigation artifacts for the audit and validation details.
