"""Upload the bundled fixture and verify its archives through the local demo API."""

import argparse
import json
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API = "http://localhost:18000/nomad-oasis/api/v1"
TOKEN_URL = (
    "http://localhost:18008/realms/fairdi_nomad_test/protocol/openid-connect/token"
)


def request_json(url, *, data=None, headers=None):
    request_headers = {"Accept": "application/json", **(headers or {})}
    with urlopen(
        Request(url, data=data, headers=request_headers), timeout=30
    ) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--upload-id", help="Check an existing upload instead of creating one"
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
    upload_id = args.upload_id
    if not upload_id:
        fixture = Path(__file__).parent / "data/data_export.zip"
        query = urlencode(
            {"file_name": fixture.name, "upload_name": "PWD demo verification"}
        )
        result = request_json(
            f"{API}/uploads?{query}",
            data=fixture.read_bytes(),
            headers={**headers, "Content-Type": "application/zip"},
        )
        upload_id = result["upload_id"]
        print(f"Created demo upload: {upload_id}", flush=True)

    deadline = time.monotonic() + 180
    while True:
        upload = request_json(f"{API}/uploads/{upload_id}", headers=headers)["data"]
        status = upload.get("process_status")
        if not upload.get("process_running") and status in {"SUCCESS", "FAILURE"}:
            if status != "SUCCESS" or upload.get("failed_entries_count", 0):
                raise RuntimeError(
                    f"Upload processing failed: {upload.get('errors', [])}"
                )
            break
        if time.monotonic() > deadline:
            raise RuntimeError(
                f"Upload still processing; retry with --upload-id {upload_id}"
            )
        time.sleep(2)

    entries = request_json(
        f"{API}/uploads/{upload_id}/entries?page_size=100", headers=headers
    )["data"]
    workflow_entry = next(
        e
        for e in entries
        if e.get("mainfile", e.get("entry_metadata", {}).get("mainfile", "")).endswith(
            "workflow.json"
        )
    )
    workflow_id = workflow_entry["entry_id"]
    archive = request_json(
        f"{API}/uploads/{upload_id}/archive/{workflow_id}", headers=headers
    )["data"]["archive"]
    tasks = archive["workflow2"]["tasks"]
    utilities = [t for t in tasks if t.get("name", "").startswith("Utility Functions")]
    references = [t["task"] for t in tasks if t.get("task")]
    if len(references) != 6 or sorted(len(t["tasks"]) for t in utilities) != [2, 3, 6]:
        raise RuntimeError(
            "Expected six calculation links and three helper groups of 2, 3, and 6"
        )
    if any(not t.get("inputs") or not t.get("outputs") for t in utilities):
        raise RuntimeError("A utility stage has lost its boundary connections")

    for reference in references:
        if "/archive/mainfile/" in reference:
            mainfile = reference.split("/archive/mainfile/", 1)[1].split("#", 1)[0]
            endpoint = f"{API}/uploads/{upload_id}/archive/mainfile/{quote(mainfile, safe='/')}"
        elif (match := re.search(r"/entries/([^/]+)/archive", reference)) or (
            match := re.search(r"/archive/([^/#]+)", reference)
        ):
            endpoint = f"{API}/uploads/{upload_id}/archive/{match[1]}"
        else:
            raise RuntimeError(f"Unrecognized calculation reference: {reference}")
        calculation = request_json(endpoint, headers=headers)["data"]["archive"]
        if not calculation.get("workflow2") or not calculation.get("run"):
            raise RuntimeError("A linked calculation lacks its parsed run or workflow")

    print("Verified: six parsed calculations and three connected utility stages.")
    print(
        f"Open: http://localhost:18000/nomad-oasis/gui/v2/projects/{upload_id}/entries/{workflow_id}"
    )


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, RuntimeError) as error:
        raise SystemExit(
            f"Demo check failed: {error}. Start `uv run --frozen poe setup` and `poe start`."
        ) from error
