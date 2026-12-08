"""Exercise the prepared PWD demo with fresh example and nested-directory uploads."""

import argparse
import ast
import hashlib
import io
import json
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from check import API, TOKEN_URL, request_json

NOTES = Path(__file__).resolve().parent
RUNTIME = NOTES.parents[1] / ".pwd-demo/specification-test"


def nested_fixture():
    with zipfile.ZipFile(NOTES / "data/data_export.zip") as archive:
        files = {
            item.filename: archive.read(item)
            for item in archive.infolist()
            if not item.is_dir()
        }
    graph_path = next(name for name in files if name.endswith("/workflow.json"))
    prefix = graph_path.rsplit("/", 1)[0]
    graph = json.loads(files[graph_path])
    moves = {}
    for node in graph["nodes"]:
        if node["id"] in (2, 8):
            old_dir = Path(node["working_directory"]).name
            branch = "branch_a" if node["id"] == 2 else "branch_b"
            node["working_directory"] = f"{branch}/run_1"
            moves[f"{prefix}/{old_dir}/"] = f"{prefix}/{branch}/run_1/"
    files[graph_path] = json.dumps(graph).encode()
    decoy = next(
        content for name, content in files.items() if name.endswith("/scf.out")
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            for old, new in moves.items():
                if name.startswith(old):
                    name = new + name[len(old) :]
                    break
            archive.writestr(name, content)
        archive.writestr(f"{prefix}/run_1/scf.out", decoy)
    return buffer.getvalue()


def wait_for_upload(upload_id, headers):
    deadline = time.monotonic() + 180
    while True:
        upload = request_json(f"{API}/uploads/{upload_id}", headers=headers)["data"]
        if not upload.get("process_running") and upload.get("process_status") in {
            "SUCCESS",
            "FAILURE",
        }:
            assert upload["process_status"] == "SUCCESS", upload.get("errors")
            assert upload.get("failed_entries_count", 0) == 0, upload
            return upload
        if time.monotonic() > deadline:
            raise RuntimeError(f"Upload timed out: {upload_id}")
        time.sleep(2)


def check_fixture(name, data, headers):
    query = urlencode(
        {
            "file_name": f"{name}.zip",
            "upload_name": f"PWD specification test {datetime.now(UTC).date().isoformat()} — {name}",
        }
    )
    upload_id = request_json(
        f"{API}/uploads?{query}",
        data=data,
        headers={**headers, "Content-Type": "application/zip"},
    )["upload_id"]
    print(f"{name}: created {upload_id}", flush=True)
    wait_for_upload(upload_id, headers)
    return inspect_fixture(name, upload_id, headers)


def check_specification(workflow, upload_id, headers, name):
    files = workflow["method"]["specification_files"]
    assert [file["role"] for file in files] == ["graph", "python_source", "environment"]
    expected_refs = {
        f"/workflow2/method/specification_files/{index}" for index in range(len(files))
    }
    actual_refs = {
        link["section"].split("#")[-1]
        for link in workflow["inputs"]
        if "/method/specification_files/" in link.get("section", "")
    }
    assert actual_refs == expected_refs
    contents = {}

    def raw_file(path):
        if path not in contents:
            request = Request(
                f"{API}/uploads/{upload_id}/raw/{quote(path, safe='/')}",
                headers=headers,
            )
            with urlopen(request, timeout=30) as response:
                contents[path] = response.read()
        return contents[path]

    for file in files:
        assert raw_file(file["file"]), file
        assert file["description"]
    environment = next(file for file in files if file["role"] == "environment")
    assert b"dependencies:" in contents[environment["file"]]
    if name != "arithmetic":
        assert b"qe=7.2" in contents[environment["file"]]
    linked = []
    for node in workflow["pwd_nodes"]:
        source = node.get("function_source")
        if not source or not source.get("file"):
            continue
        tree = ast.parse(raw_file(source["file"]))
        function = next(
            item
            for item in tree.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            and item.name == source["function_name"]
        )
        assert source["line_start"] <= function.lineno
        assert source["line_end"] == function.end_lineno
        assert source["description"]
        linked.append(
            {
                key: source[key]
                for key in ("module", "function_name", "file", "line_start", "line_end")
            }
        )
    assert len(linked) == (3 if name == "arithmetic" else 9)
    return {
        "files": [
            {
                "role": file["role"],
                "file": file["file"],
                "sha256": hashlib.sha256(contents[file["file"]]).hexdigest(),
            }
            for file in files
        ],
        "function_links": linked,
    }


def inspect_fixture(name, upload_id, headers):
    entries = request_json(
        f"{API}/uploads/{upload_id}/entries?page_size=100", headers=headers
    )["data"]
    workflow_entry = next(
        entry
        for entry in entries
        if entry.get(
            "mainfile", entry.get("entry_metadata", {}).get("mainfile", "")
        ).endswith("workflow.json")
    )
    entry_id = workflow_entry["entry_id"]
    archive = request_json(
        f"{API}/uploads/{upload_id}/archive/{entry_id}", headers=headers
    )["data"]["archive"]
    workflow = archive["workflow2"]
    tasks = workflow["tasks"]
    utilities = [
        task for task in tasks if task.get("name", "").startswith("Utility Functions")
    ]
    references = [task["task"] for task in tasks if task.get("task")]
    functions = [
        node for node in workflow["pwd_nodes"] if node.get("node_type") == "function"
    ]
    assert functions and all(
        node.get("function_source", {}).get("source_path") for node in functions
    )
    if name == "arithmetic":
        assert len(tasks) == 3 and not utilities and not references
        assert all(task.get("section") for task in tasks)
    else:
        assert len(tasks) == 9
        assert [len(task["tasks"]) for task in utilities] == [2, 6, 3]
        assert all(task.get("inputs") and task.get("outputs") for task in utilities)
        assert all(
            child.get("section") for task in utilities for child in task["tasks"]
        )
        assert len(references) == (0 if name == "quantum_espresso" else 6)
    targets = []
    for reference in references:
        path = reference.split("/archive/mainfile/", 1)[1].split("#", 1)[0]
        calculation = request_json(
            f"{API}/uploads/{upload_id}/archive/mainfile/{quote(path, safe='/')}",
            headers=headers,
        )["data"]["archive"]
        assert calculation.get("run") and calculation.get("workflow2")
        targets.append({"path": path, "entry_id": calculation["metadata"]["entry_id"]})
    if name == "data_export_nested":
        actual = {target["path"] for target in targets}
        assert "data_export/branch_a/run_1/scf.out" in actual
        assert "data_export/branch_b/run_1/scf.out" in actual
        assert "data_export/run_1/scf.out" not in actual
        assert len({target["entry_id"] for target in targets}) == 6
    result = {
        "name": name,
        "upload_id": upload_id,
        "workflow_id": entry_id,
        "url": f"http://localhost:18000/nomad-oasis/gui/v2/projects/{upload_id}/entries/{entry_id}",
        "entries": len(entries),
        "tasks": len(tasks),
        "utility_group_sizes": [len(task["tasks"]) for task in utilities],
        "function_sources": len(functions),
        "targets": targets,
        "specification": check_specification(workflow, upload_id, headers, name),
    }
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reprocess-existing",
        action="store_true",
        help="Reprocess uploads from the previous results file",
    )
    args = parser.parse_args()
    token = request_json(
        TOKEN_URL,
        data=urlencode(
            {
                "client_id": "nomad_public",
                "grant_type": "password",
                "username": "test",
                "password": "password",
            }
        ).encode(),
    )["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    RUNTIME.mkdir(parents=True, exist_ok=True)
    results_path = RUNTIME / "results.json"
    results = json.loads(results_path.read_text()) if args.reprocess_existing else []
    if not args.reprocess_existing:
        for name in [
            "arithmetic",
            "quantum_espresso",
            "data_export",
            "data_export_nested",
        ]:
            data = (
                nested_fixture()
                if name == "data_export_nested"
                else (NOTES / f"data/{name}.zip").read_bytes()
            )
            if name == "data_export_nested":
                (RUNTIME / f"{name}.zip").write_bytes(data)
            results.append(check_fixture(name, data, headers))
            results_path.write_text(json.dumps(results, indent=2) + "\n")
    for index, original in enumerate(results):
        upload_id = original["upload_id"]
        request_json(
            f"{API}/uploads/{upload_id}/action/process", data=b"", headers=headers
        )
        wait_for_upload(upload_id, headers)
        reprocessed = inspect_fixture(original["name"], upload_id, headers)
        for field in (
            "workflow_id",
            "entries",
            "tasks",
            "utility_group_sizes",
            "function_sources",
            "targets",
            "specification",
        ):
            assert reprocessed[field] == original[field], (field, original, reprocessed)
        reprocessed["reprocessed"] = True
        results[index] = reprocessed
        results_path.write_text(json.dumps(results, indent=2) + "\n")
    print(
        f"API checks and reprocessing passed for all four uploads. Results: {results_path}"
    )


if __name__ == "__main__":
    main()
