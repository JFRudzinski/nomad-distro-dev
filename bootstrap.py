"""Initialize the modern snapshot, including its bundled local source commits."""

import subprocess
from pathlib import Path

ROOT = Path.cwd()
SOURCES = {
    'nomad-FAIR': ('https://gitlab.mpcdf.mpg.de/nomad-lab/nomad-FAIR.git', 'd0c172df3b84c62a99bd954449efa5a8272ff982'),
    'nomad-gui': ('https://gitlab.mpcdf.mpg.de/nomad-lab/nomad-gui.git', 'f91dcd78f6d5a1b6e4c77e5e5b4da75742a98c40'),
}


def main():
    if not (ROOT / 'source-bundles').is_dir():
        raise SystemExit('Run this command from the modern reproduction checkout')
    for name, (repository, revision) in SOURCES.items():
        destination = ROOT / 'packages' / name
        if not (destination / '.git').exists():
            subprocess.run(['git', 'clone', '--depth=1', '--branch', 'v2.0.0', repository, str(destination)], check=True)
        present = subprocess.run(['git', '-C', str(destination), 'cat-file', '-e', revision + '^{commit}'], capture_output=True)
        if present.returncode:
            bundle = ROOT / 'source-bundles' / (name + '.bundle')
            prerequisites = []
            with bundle.open('rb') as source:
                for line in source:
                    if line == b'\n':
                        break
                    if line.startswith(b'-'):
                        prerequisites.append(line[1:41].decode('ascii'))
            for commit in prerequisites:
                available = subprocess.run(['git', '-C', str(destination), 'cat-file', '-e', commit + '^{commit}'], capture_output=True)
                if available.returncode:
                    subprocess.run(['git', '-C', str(destination), 'fetch', '--depth=1', 'origin', commit], check=True)
            subprocess.run(['git', '-C', str(destination), 'fetch', str(bundle), 'HEAD'], check=True)
        subprocess.run(['git', '-C', str(destination), 'checkout', '--detach', revision], check=True)
    subprocess.run(['git', 'submodule', 'update', '--init', '--recursive', '--depth', '1'], check=True)


if __name__ == '__main__':
    main()
