"""Prepare disposable local identity-provider data from the pinned GUI source."""

import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    source = root / "packages/nomad-gui/infra/import"
    realm_file = source / "fairdi_nomad_test-realm.json"
    if not realm_file.is_file():
        raise SystemExit(
            "Initialize submodules: git submodule update --init --recursive"
        )
    destination = root / ".pwd-demo/keycloak-import"
    destination.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.glob("*.json")):
        realm = json.loads(path.read_text())
        if path.name == realm_file.name:
            client = next(
                c for c in realm["clients"] if c["clientId"] == "nomad_public"
            )
            callback = "http://localhost:18000/*"
            if callback not in client["redirectUris"]:
                client["redirectUris"].append(callback)
            origin = "http://localhost:18000"
            if origin not in client["webOrigins"]:
                client["webOrigins"].append(origin)
        (destination / path.name).write_text(json.dumps(realm, indent=2) + "\n")
    print("Prepared local Keycloak imports in .pwd-demo/keycloak-import")


if __name__ == "__main__":
    main()
